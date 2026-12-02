"""Publica los centros de vóxel e identidades estimados por G19 con ROS 2."""

import csv
import struct
from pathlib import Path

import rclpy
from rclpy.executors import ExternalShutdownException
from rclpy.qos import DurabilityPolicy, QoSProfile
from sensor_msgs.msg import PointCloud2, PointField
from std_msgs.msg import Header
from visualization_msgs.msg import Marker, MarkerArray

SOURCE = Path(__file__).parent / "evidencia/multivista/mapa-predicho.csv"
QOS = QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL)


def messages(header, source=SOURCE):
    """Empaqueta XYZ float32 y clase/instancia uint32 little-endian por punto."""
    payload = bytearray()
    groups = {}
    with source.open() as stream:
        for row in csv.DictReader(stream):
            xyz = [float(row[k]) for k in ("x_m", "y_m", "z_m")]
            label, identity = int(row["clase"]), int(row["instancia"])
            payload.extend(struct.pack("<fffII", *xyz, label, identity))
            groups.setdefault(identity, []).append(xyz)
    fields = [
        PointField(
            name=name,
            offset=i * 4,
            datatype=(PointField.FLOAT32 if i < 3 else PointField.UINT32),
            count=1,
        )
        for i, name in enumerate(("x", "y", "z", "class_id", "instance_id"))
    ]
    cloud = PointCloud2(
        header=header,
        height=1,
        width=len(payload) // 20,
        fields=fields,
        is_bigendian=False,
        point_step=20,
        row_step=len(payload),
        is_dense=True,
        data=bytes(payload),
    )
    markers = MarkerArray()
    for identity, points in groups.items():
        marker = Marker(
            header=header,
            ns="g19",
            id=identity,
            type=Marker.TEXT_VIEW_FACING,
            action=Marker.ADD,
        )
        centroid = [sum(v) / len(points) for v in zip(*points)]
        marker.pose.position.x, marker.pose.position.y, marker.pose.position.z = (
            centroid
        )
        marker.pose.position.z += 0.06
        marker.pose.orientation.w = marker.color.a = 1.0
        marker.color.r = marker.color.g = marker.color.b = 1.0
        marker.scale.z = 0.04
        marker.text = f"ID {identity}"
        markers.markers.append(marker)
    return cloud, markers


def main():
    """Mantiene ambos tópicos disponibles para suscriptores tardíos y RViz."""
    rclpy.init()
    node = rclpy.create_node("mapa_g19")
    try:
        cloud = node.create_publisher(PointCloud2, "/g19/mapa", QOS)
        markers = node.create_publisher(MarkerArray, "/g19/instancias", QOS)
        msg, labels = messages(
            Header(frame_id="map", stamp=node.get_clock().now().to_msg())
        )
        cloud.publish(msg)
        markers.publish(labels)
        rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == "__main__":
    main()

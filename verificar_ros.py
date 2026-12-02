"""Prueba extremo a extremo en un dominio ROS aislado y solo por loopback."""

import csv
import os
import struct
import subprocess
import sys
import time
from pathlib import Path

os.environ.setdefault("ROS_DOMAIN_ID", "119")
os.environ["ROS_LOCALHOST_ONLY"] = "1"
from publicar_ros import QOS, SOURCE, MarkerArray, PointCloud2, rclpy


def main():
    """Comprueba entrega DDS, campos, coordenadas e identidades contra el CSV."""
    with SOURCE.open() as stream:
        rows = list(csv.DictReader(stream))
    pub = subprocess.Popen(
        [sys.executable, str(Path(__file__).with_name("publicar_ros.py"))]
    )
    try:
        rclpy.init()
        node = rclpy.create_node("verificar_g19")
        received = {}
        node.create_subscription(
            PointCloud2, "/g19/mapa", lambda m: received.update(cloud=m), QOS
        )
        node.create_subscription(
            MarkerArray, "/g19/instancias", lambda m: received.update(markers=m), QOS
        )
        deadline = time.monotonic() + 15
        while len(received) < 2 and time.monotonic() < deadline and pub.poll() is None:
            rclpy.spin_once(node, timeout_sec=0.15)
        cloud, markers = received["cloud"], received["markers"]
        assert (
            cloud.header.frame_id == "map"
            and cloud.width == len(rows)
            and cloud.point_step == 20
        )
        assert [f.name for f in cloud.fields] == [
            "x",
            "y",
            "z",
            "class_id",
            "instance_id",
        ]
        for point, row in zip(
            struct.iter_unpack("<fffII", cloud.data), rows, strict=True
        ):
            assert all(
                abs(a - float(row[k])) < 1e-6
                for a, k in zip(point[:3], ("x_m", "y_m", "z_m"))
            )
            assert point[3:] == (int(row["clase"]), int(row["instancia"]))
        assert {m.id for m in markers.markers} == {
            int(row["instancia"]) for row in rows
        }
        print(
            f"ROS 2: {cloud.width} puntos verificados y {len(markers.markers)} marcadores."
        )
    finally:
        pub.terminate()
        pub.wait(timeout=10)
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == "__main__":
    main()

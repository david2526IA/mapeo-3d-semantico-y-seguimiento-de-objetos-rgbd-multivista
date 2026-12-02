"""Odometría RGB-D por flujo óptico bidireccional y PnP robusto."""

import csv

import cv2
import numpy as np

from evaluar import DEST, evaluate


def estimate(previous, current, depth, camera):
    """Calcula la transformación cámara anterior → cámara actual sin poses externas."""
    a, b = [cv2.cvtColor(im, cv2.COLOR_RGB2GRAY) for im in (previous, current)]
    corners = cv2.goodFeaturesToTrack(a, 600, 0.008, 4)
    if corners is None or len(corners) < 6:
        raise ValueError("Textura insuficiente para odometría")
    opts = {"winSize": (21, 21), "maxLevel": 3}
    target, ok, _ = cv2.calcOpticalFlowPyrLK(a, b, corners, None, **opts)
    reverse, back, _ = cv2.calcOpticalFlowPyrLK(b, a, target, None, **opts)
    xy = corners[:, 0]
    x, y = np.rint(xy).astype(int).T
    z = depth[y, x]
    valid = (
        (ok[:, 0] > 0)
        & (back[:, 0] > 0)
        & (np.linalg.norm(reverse[:, 0] - xy, axis=1) < 0.8)
        & (z > 0)
        & (z < 3)
    )
    # Descarta discontinuidades donde la profundidad de una esquina es ambigua.
    kernel = np.ones((3, 3), np.uint8)
    valid &= (cv2.dilate(depth, kernel) - cv2.erode(depth, kernel))[y, x] < 0.035
    xyz = np.column_stack(
        (
            (xy[:, 0] - camera[0, 2]) * z / camera[0, 0],
            (xy[:, 1] - camera[1, 2]) * z / camera[1, 1],
            z,
        )
    )
    src, dst = xyz[valid], target[:, 0][valid]
    if len(src) < 6:
        raise ValueError("Correspondencias insuficientes para PnP")
    success, r, t, inliers = cv2.solvePnPRansac(
        src,
        dst,
        camera,
        None,
        iterationsCount=300,
        reprojectionError=2,
        confidence=0.999,
        flags=cv2.SOLVEPNP_EPNP,
    )
    if not success or inliers is None or len(inliers) < 6:
        raise ValueError("Pose sin consenso suficiente")
    idx = inliers.ravel()
    r, t = cv2.solvePnPRefineLM(src[idx], dst[idx], camera, None, r, t)
    transform = np.eye(4)
    transform[:3, :3], transform[:3, 3] = cv2.Rodrigues(r)[0], t.ravel()
    return transform, len(src), len(idx)


def main(dest=DEST):
    """Ancla la primera cámara y evalúa las ocho transformaciones estimadas."""
    cv2.setRNGSeed(1901)
    poses = []
    previous = None
    previous_depth = None
    with (dest / "odometria.csv").open("w", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(
            [
                "vista",
                "correspondencias",
                "inliers",
                "error_posicion_mm",
                "error_angular_grados",
            ]
        )
        for i, path in enumerate(sorted(dest.glob("vista-*.npz"))):
            with np.load(path) as data:
                rgb, z, rotation, origin = (
                    data[k] for k in ("rgb", "depth", "rotation", "origin")
                )
            if previous is None:
                pose = np.eye(4)
                pose[:3, :3], pose[:3, 3] = rotation, origin
                h, w = z.shape
                f = h / (2 * np.tan(np.deg2rad(23)))
                camera = np.array([[f, 0, (w - 1) / 2], [0, f, (h - 1) / 2], [0, 0, 1]])
                n = count = 0
            else:
                motion, n, count = estimate(previous, rgb, previous_depth, camera)
                pose = pose @ np.linalg.inv(motion)
            poses.append(pose.copy())
            angle = np.arccos(
                np.clip((np.trace(rotation.T @ pose[:3, :3]) - 1) / 2, -1, 1)
            )
            writer.writerow(
                [
                    i,
                    n,
                    count,
                    1000 * np.linalg.norm(origin - pose[:3, 3]),
                    np.rad2deg(angle),
                ]
            )
            previous, previous_depth = rgb, z
    np.save(dest / "poses-estimadas.npy", poses)
    with (dest / "mapa-odometria.csv").open("w", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(
            [
                "pose",
                "pistas",
                "cambios",
                "ausencias",
                "precision",
                "completitud",
                "iou",
            ]
        )
        for label, sequence in (("conocida", None), ("estimada", poses)):
            scores, _ = evaluate(0, 0, False, poses=sequence, source=dest)
            writer.writerow([label, *scores])


if __name__ == "__main__":
    main()

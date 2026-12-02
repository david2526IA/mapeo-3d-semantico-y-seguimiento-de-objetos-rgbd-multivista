"""Refina la odometría mediante ICP proyectivo punto a plano sobre pares RGB-D."""

import csv

import cv2
import numpy as np

from evaluar import DEST, evaluate
from multivista import backproject


def refine(source, target, initial):
    """Transforma puntos de la cámara actual a la anterior, partiendo de odometría."""
    h, w = target.shape
    f = h / (2 * np.tan(np.deg2rad(23)))
    plane = backproject(target, np.eye(3), np.zeros(3))
    normals = np.cross(np.gradient(plane, axis=0), np.gradient(plane, axis=1))
    norms = np.linalg.norm(normals, axis=-1, keepdims=True)
    normals /= np.maximum(norms, 1e-12)
    edges = np.abs(np.gradient(target, axis=0)) + np.abs(np.gradient(target, axis=1))
    pts = backproject(source, np.eye(3), np.zeros(3))[::2, ::2].reshape(-1, 3)
    pts = pts[(pts[:, 2] > 0.1) & (pts[:, 2] < 2.5)]
    transform = initial.copy()
    for iteration in range(15):
        p = pts @ transform[:3, :3].T + transform[:3, 3]
        p = p[p[:, 2] > 0.1]
        uv = np.rint(p[:, :2] * f / p[:, 2, None] + [(w - 1) / 2, (h - 1) / 2]).astype(
            int
        )
        valid = (
            (uv[:, 0] >= 1) & (uv[:, 0] < w - 1) & (uv[:, 1] >= 1) & (uv[:, 1] < h - 1)
        )
        u, v = uv[valid].T
        p = p[valid]
        q, n = plane[v, u], normals[v, u]
        valid = (
            (np.linalg.norm(p - q, axis=1) < 0.025)
            & (edges[v, u] < 0.02)
            & (norms[v, u, 0] > 1e-10)
        )
        p, q, n = p[valid], q[valid], n[valid]
        if len(p) < 40:
            break
        residual = np.sum((p - q) * n, axis=1)
        weight = np.sqrt(np.minimum(1, 0.004 / np.maximum(np.abs(residual), 1e-12)))
        design = np.column_stack([np.cross(p, n), n])
        delta, _, rank, _ = np.linalg.lstsq(
            design * weight[:, None], -residual * weight, rcond=1e-6
        )
        if rank < 6 or np.linalg.norm(delta) > 0.08:
            break
        step = np.eye(4)
        step[:3, :3] = cv2.Rodrigues(delta[:3])[0]
        step[:3, 3] = delta[3:]
        transform = step @ transform
        if np.linalg.norm(delta) < 1e-6:
            break
    return transform


def main(dest=DEST):
    """Compara poses, errores de centro óptico y fusión con la misma segmentación."""
    files = sorted(dest.glob("vista-*.npz"))
    initial = np.load(dest / "poses-estimadas.npy")
    trajectory = [initial[0]]
    previous = None
    errors = []
    for i, path in enumerate(files):
        with np.load(path) as data:
            depth, truth = data["depth"], data["origin"]
        if previous is not None:
            relative = np.linalg.solve(initial[i - 1], initial[i])
            trajectory.append(trajectory[-1] @ refine(depth, previous, relative))
        errors.append(
            [
                i,
                1000 * np.linalg.norm(initial[i, :3, 3] - truth),
                1000 * np.linalg.norm(trajectory[i][:3, 3] - truth),
            ]
        )
        previous = depth
    np.savetxt(
        dest / "error-icp.csv",
        errors,
        delimiter=",",
        header="vista,pnp_mm,pnp_icp_mm",
        comments="",
        fmt=["%d", "%.6f", "%.6f"],
    )
    with (dest / "mapa-icp.csv").open("w", newline="") as stream:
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
        for name, poses in (("pnp", initial), ("pnp_icp", trajectory)):
            scores, _ = evaluate(0, 0, False, poses=poses, source=dest)
            writer.writerow([name, *scores])


if __name__ == "__main__":
    main()

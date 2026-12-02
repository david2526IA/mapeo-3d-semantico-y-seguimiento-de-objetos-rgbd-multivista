"""Banco RGB-D sintetico. Coordenadas de camara en metros, Z hacia delante."""

import csv
from pathlib import Path

import cv2
import numpy as np

OUT = Path(__file__).parent / "evidencia"
W, H, F = 320, 240, 280
V, U = np.indices((H, W))
RAYS = np.stack(
    ((U - (W - 1) / 2) / F, (V - (H - 1) / 2) / F, np.ones_like(U)), axis=-1
)
COLORS = np.array([[82, 79, 76], [48, 92, 207], [158, 177, 52]])  # BGR


def capture(seed):
    """Intersecta rayos con dos esferas y un plano. Conserva la superficie visible."""
    rng = np.random.default_rng(seed)
    depth = np.full((H, W), 1.65)
    labels = np.zeros((H, W), np.uint8)
    a = (RAYS**2).sum(axis=-1)
    for cls, x in enumerate((-0.13, 0.14), 1):
        center = np.array([x, 0, 1.12]) + rng.uniform(-0.07, 0.07, 3)
        b = RAYS @ center
        disc = b * b - a * (center @ center - 0.16**2)
        z = (b - np.sqrt(np.maximum(disc, 0))) / a
        visible = (disc >= 0) & (z < depth)
        depth[visible], labels[visible] = z[visible], cls
    rgb = np.clip(
        COLORS[labels] * rng.uniform(0.72, 1.15) + rng.normal(0, 16, (H, W, 3)), 0, 255
    ).astype(np.uint8)
    observed = depth + rng.normal(0, 0.004, depth.shape)
    observed[rng.random(depth.shape) < 0.05] = np.nan
    return rgb, observed, depth, labels


def classify(rgb):
    """Clasifica por distancia euclidea a tres prototipos cromaticos fijos."""
    return ((rgb[:, :, None].astype(float) - COLORS) ** 2).sum(-1).argmin(-1)


def run():
    """Evalua escenas independientes y guarda imagen, nube ASCII y resultados por semilla."""
    rows = []
    for seed in range(20):
        rgb, z, truth, labels = capture(seed)
        pred = classify(rgb)
        valid = np.isfinite(z)
        xyz = RAYS * z[..., None]
        errors = xyz[valid] - (RAYS * truth[..., None])[valid]
        ious = [
            np.count_nonzero((labels == k) & (pred == k))
            / np.count_nonzero((labels == k) | (pred == k))
            for k in (1, 2)
        ]
        rows.append(
            (seed, *ious, valid.mean(), 1000 * np.sqrt((errors**2).sum(1).mean()))
        )
        if seed == 0:
            panel = np.hstack(
                [
                    rgb,
                    cv2.applyColorMap(
                        np.uint8(255 * np.nan_to_num(z) / 2), cv2.COLORMAP_VIRIDIS
                    ),
                    COLORS[pred].astype(np.uint8),
                ]
            )
            if not cv2.imwrite(str(OUT / "rgb-profundidad-clases.png"), panel):
                raise OSError("Error al guardar la imagen")
            points = np.column_stack(
                [xyz[valid], COLORS[pred[valid]][:, ::-1], pred[valid]]
            )
            header = (
                f"ply\nformat ascii 1.0\nelement vertex {len(points)}\n"
                + "".join("property float " + k + "\n" for k in "xyz")
                + "".join(
                    "property uchar " + k + "\n"
                    for k in ("red", "green", "blue", "class")
                )
                + "end_header"
            )
            np.savetxt(
                OUT / "escena.ply",
                points,
                fmt="%.6f %.6f %.6f %d %d %d %d",
                header=header,
                comments="",
            )
    with (OUT / "resultados.csv").open("w", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["semilla", "iou_roja", "iou_verde", "cobertura", "rmse_3d_mm"])
        writer.writerows(rows)
    print(np.mean(rows, axis=0)[1:])


if __name__ == "__main__":
    run()

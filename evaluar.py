"""Ablación pareada sobre la trayectoria archivada; todas las condiciones comparten vistas."""

import csv
from pathlib import Path

import cv2
import numpy as np

from multivista import VOXEL, backproject
from seguimiento import associate, detections, voxelize

DEST = Path(__file__).parent / "evidencia/multivista"


def evaluate(
    noise,
    drift,
    oracle,
    *,
    poses=None,
    depths=None,
    segments=None,
    map_path=None,
    source=DEST,
):
    """Calcula geometría sobre superficies visibles e identidades por mayoría de píxeles."""
    tracks, reference, previous = [], set(), {}
    switches = missed = 0
    frames = []
    for i, path in enumerate(sorted(source.glob("vista-*.npz"))):
        with np.load(path) as data:
            rgb, z, gt, rot, pos = (
                data[key] for key in ("rgb", "depth", "ids", "rotation", "origin")
            )
        xyz = backproject(z, rot, pos)
        reference.update(voxelize(xyz[gt > 0]))
        rng = np.random.default_rng(600 + i)
        measured = z + noise * rng.normal(size=z.shape)
        if depths is not None:
            measured = depths[i]
        if poses is not None:
            rot, pos = poses[i][:3, :3], poses[i][:3, 3]
        xyz = backproject(measured, rot, pos + [i * drift, 0, 0])
        masks = (
            [(1 if k < 3 else 2, gt == k) for k in (1, 2, 3)]
            if oracle
            else (list(detections(rgb)) if segments is None else segments[i])
        )
        masks = [(category, mask & np.isfinite(measured)) for category, mask in masks]
        observations = [
            (category, voxelize(xyz[mask])) for category, mask in masks if mask.any()
        ]
        masks = [mask for _, mask in masks if mask.any()]
        predicted = np.zeros_like(gt)
        annotated = cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)
        for mask, label in zip(masks, associate(tracks, observations), strict=True):
            predicted[mask] = label
            y, x = np.mean(np.where(mask), axis=1).astype(int)
            cv2.putText(
                annotated,
                f"ID {label}",
                (x - 12, y),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.45,
                (255, 255, 255),
                1,
                cv2.LINE_AA,
            )
        frames.append(annotated)
        for k in (1, 2, 3):
            values = predicted[gt == k]
            if not values.size:
                continue
            counts = np.bincount(values)
            label = counts.argmax()
            if label == 0 or counts[label] <= values.size / 2:
                missed += 1
                continue
            switches += int(k in previous and previous[k] != label)
            previous[k] = label
    actual = set().union(*(t.cells for t in tracks))
    if map_path is not None:
        with map_path.open("w", newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow(["x_m", "y_m", "z_m", "clase", "instancia"])
            for index, track in enumerate(tracks, 1):
                for cell in sorted(track.cells):
                    xyz = (np.array(cell) + 0.5) * VOXEL
                    writer.writerow([*xyz, track.category, index])
    common = len(reference & actual)
    return (
        len(tracks),
        switches,
        missed,
        common / max(1, len(actual)),
        common / len(reference),
        common / len(actual | reference),
    ), frames


def main():
    """Guarda el factorial completo y las nueve vistas anotadas de la condición nominal."""
    with (DEST / "ablacion.csv").open("w", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(
            [
                "sigma_z_m",
                "deriva_x_m_por_vista",
                "mascaras_oraculo",
                "pistas",
                "cambios",
                "ausencias",
                "precision",
                "completitud",
                "iou_geometrica",
            ]
        )
        for noise in (0, 0.004):
            for drift in (0, 0.002):
                for oracle in (False, True):
                    metrics, frames = evaluate(
                        noise,
                        drift,
                        oracle,
                        map_path=(
                            DEST / "mapa-predicho.csv"
                            if not (noise or drift or oracle)
                            else None
                        ),
                    )
                    writer.writerow((noise, drift, oracle, *metrics))
                    if not (noise or drift or oracle):
                        for i, frame in enumerate(frames):
                            if not cv2.imwrite(
                                str(DEST / f"seguimiento-{i}.png"), frame
                            ):
                                raise OSError("Error guardando fotograma")


if __name__ == "__main__":
    main()

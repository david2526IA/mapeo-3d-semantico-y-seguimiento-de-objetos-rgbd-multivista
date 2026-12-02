"""Mide trayectorias pareadas y localiza fallos de profundidad por pieza."""

import csv
from pathlib import Path
from tempfile import TemporaryDirectory

import cv2
import numpy as np

import estereo
import icp
import odometria
from estudio import save_scene
from multivista import ROOT, backproject

ROUTES = {
    "cerrada": (-0.45, 0.45, 9),
    "nominal": (-0.85, 0.85, 9),
    "amplia": (-1.35, 1.35, 9),
    "dispersa": (-0.85, 0.85, 5),
}
OUT = ROOT / "evidencia"


def rows(dest, name):
    """Recupera las métricas de una etapa ya ejecutada."""
    with (dest / f"{name}.csv").open() as stream:
        return list(csv.DictReader(stream))


def panel(rgb, ref, z, gt):
    """Alinea RGB, profundidades con escala común y error en píxeles de objeto."""

    def color(values, maximum, cmap, valid):
        image = cv2.applyColorMap(
            np.uint8(255 * np.clip(np.nan_to_num(values) / maximum, 0, 1)), cmap
        )
        image[~valid] = 0
        return image

    views = [
        cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR),
        color(ref, 1.6, cv2.COLORMAP_VIRIDIS, gt > 0),
        color(z, 1.6, cv2.COLORMAP_VIRIDIS, (gt > 0) & np.isfinite(z)),
        color(
            abs(z - ref) * 1000, 100, cv2.COLORMAP_INFERNO, (gt > 0) & np.isfinite(z)
        ),
    ]
    for image, title in zip(
        views,
        (
            "RGB simulado",
            "Z referencia 0-1.6 m",
            "Z estereo 0-1.6 m",
            "Error axial 0-100 mm",
        ),
        strict=True,
    ):
        cv2.rectangle(image, (0, 0), (image.shape[1], 25), (0, 0, 0), -1)
        cv2.putText(
            image,
            title,
            (6, 17),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.46,
            (255, 255, 255),
            1,
            cv2.LINE_AA,
        )
    return np.hstack(views)


def main():
    """Conserva fallos de pose y todos los resultados en CSV."""
    worst = (-1, None, None)
    with (
        (OUT / "recorridos.csv").open("w", newline="") as stream,
        (OUT / "fallos-por-pieza.csv").open("w", newline="") as detail,
    ):
        writer = csv.writer(stream)
        writer.writerow(
            [
                "semilla",
                "recorrido",
                "paso_grados",
                "metodo",
                "pistas",
                "cambios",
                "ausencias",
                "precision",
                "completitud",
                "iou",
                "estado",
            ]
        )
        dw = csv.writer(detail)
        dw.writerow(
            [
                "semilla",
                "recorrido",
                "vista",
                "pieza",
                "pixeles",
                "validos",
                "mae_mm",
                "voxel_mm",
                "iou_con_mascara_exacta",
            ]
        )
        for route, (a, b, count) in ROUTES.items():
            angles = np.linspace(a, b, count)
            for seed in range(19000, 19020):
                with TemporaryDirectory() as folder:
                    dest = Path(folder)
                    save_scene(seed, dest, angles=angles)
                    prefix = [seed, route, np.rad2deg(angles[1] - angles[0])]
                    try:
                        odometria.main(dest)
                        icp.main(dest)
                    except (ValueError, cv2.error) as error:
                        writer.writerow([*prefix, "pnp_icp", *[""] * 6, str(error)])
                        methods = ("conocida",)
                    else:
                        methods = ("conocida", "odometria_rgbd")
                        for row in rows(dest, "mapa-icp"):
                            writer.writerow([*prefix, *row.values(), "ok"])
                    estereo.main(
                        dest, seed=seed, save_depth=True, use_odometry=len(methods) > 1
                    )
                    for row in rows(dest, "mapa-estereo"):
                        if row["pose"] in methods:
                            writer.writerow(
                                [
                                    *prefix,
                                    "estereo_" + row["pose"],
                                    *list(row.values())[1:],
                                    "ok",
                                ]
                            )
                    for i, z in enumerate(np.load(dest / "profundidad-estereo.npy")):
                        with np.load(dest / f"vista-{i}.npz") as data:
                            rgb, ref, gt, rot, pos = (
                                data[k]
                                for k in ("rgb", "depth", "ids", "rotation", "origin")
                            )
                        xyz, ideal = (
                            backproject(z, rot, pos),
                            backproject(ref, rot, pos),
                        )
                        for k in (1, 2, 3):
                            mask = gt == k
                            valid = mask & np.isfinite(z)
                            mae = (
                                float(np.mean(abs(z[valid] - ref[valid])) * 1000)
                                if valid.any()
                                else None
                            )
                            for mm in (4, 8, 16):
                                ref_cells = set(
                                    map(
                                        tuple,
                                        np.floor(ideal[mask] * 1000 / mm).astype(int),
                                    )
                                )
                                cells = set(
                                    map(
                                        tuple,
                                        np.floor(xyz[valid] * 1000 / mm).astype(int),
                                    )
                                )
                                union = ref_cells | cells
                                dw.writerow(
                                    [
                                        seed,
                                        route,
                                        i,
                                        k,
                                        mask.sum(),
                                        valid.sum(),
                                        mae,
                                        mm,
                                        len(ref_cells & cells) / len(union)
                                        if union
                                        else "",
                                    ]
                                )
                            if mae is not None and mae > worst[0]:
                                worst = (
                                    mae,
                                    (seed, route, i, k),
                                    panel(rgb, ref, z, gt),
                                )
    mae, location, image = worst
    if not cv2.imwrite(str(OUT / "fallo-estereo.png"), image):
        raise OSError("No se pudo guardar el caso visual")
    print(location, mae)


if __name__ == "__main__":
    main()

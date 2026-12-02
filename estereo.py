"""Estima profundidad métrica con un par estéreo rectificado y disparidad SGBM."""

import csv

import cv2
import mujoco as mj
import numpy as np

from evaluar import DEST, evaluate
from multivista import HEIGHT, WIDTH, scene_model

BASELINE = 0.07


def main(dest=DEST, *, seed=None, save_depth=False, use_odometry=True):
    """Renderiza la cámara derecha y evalúa profundidad y mapa con píxeles válidos."""
    model = scene_model(seed)
    model.cam_mode[0] = mj.mjtCamLight.mjCAMLIGHT_FIXED
    data = mj.MjData(model)
    matcher = cv2.StereoSGBM_create(
        minDisparity=0,
        numDisparities=48,
        blockSize=5,
        P1=8 * 25,
        P2=32 * 25,
        uniquenessRatio=8,
        speckleWindowSize=50,
        speckleRange=2,
        disp12MaxDiff=1,
    )
    f = HEIGHT / (2 * np.tan(np.deg2rad(23)))
    depths = []
    with (
        mj.Renderer(model, HEIGHT, WIDTH) as renderer,
        (dest / "estereo.csv").open("w", newline="") as stream,
    ):
        writer = csv.writer(stream)
        writer.writerow(
            ["vista", "pixeles_objeto", "validos", "cobertura", "mae_mm", "rmse_mm"]
        )
        for i, path in enumerate(sorted(dest.glob("vista-*.npz"))):
            with np.load(path) as d:
                left, rot, pos, gt, ref = (
                    d[k] for k in ("rgb", "rotation", "origin", "ids", "depth")
                )
            model.cam_pos[0] = pos + BASELINE * rot[:, 0]
            mj.mju_mat2Quat(model.cam_quat[0], (rot @ np.diag([1, -1, -1])).ravel())
            mj.mj_forward(model, data)
            renderer.update_scene(data, camera="sensor")
            right = renderer.render()
            a, b = [cv2.cvtColor(im, cv2.COLOR_RGB2GRAY) for im in (left, right)]
            disp = matcher.compute(a, b).astype(float) / 16
            z = np.full(disp.shape, np.nan)
            np.divide(f * BASELINE, disp, out=z, where=disp > 0)
            valid = np.isfinite(z) & (gt > 0)
            err = (z[valid] - ref[valid]) * 1000
            writer.writerow(
                [
                    i,
                    (gt > 0).sum(),
                    valid.sum(),
                    valid.sum() / (gt > 0).sum(),
                    np.abs(err).mean(),
                    np.sqrt(np.mean(err**2)),
                ]
            )
            depths.append(z)
    if save_depth:
        np.save(dest / "profundidad-estereo.npy", depths)
    with (dest / "mapa-estereo.csv").open("w", newline="") as stream:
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
        conditions = [("conocida", None)]
        if use_odometry:
            conditions.append(("odometria_rgbd", np.load(dest / "poses-estimadas.npy")))
        for label, poses in conditions:
            scores, _ = evaluate(0, 0, False, poses=poses, depths=depths, source=dest)
            writer.writerow([label, *scores])


if __name__ == "__main__":
    main()

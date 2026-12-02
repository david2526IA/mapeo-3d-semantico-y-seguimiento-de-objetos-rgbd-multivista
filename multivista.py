"""Adquisición RGB-D multivista y fusión en el marco métrico del banco G19."""

import tomllib
from pathlib import Path

import cv2
import mujoco as mj
import numpy as np

ROOT = Path(__file__).resolve().parent
HEIGHT, WIDTH = 240, 320
with (ROOT / "config/banco.toml").open("rb") as stream:
    CONFIG = tomllib.load(stream)
VOXEL = CONFIG["mapa"]["voxel_m"]
if not np.isfinite(VOXEL) or VOXEL <= 0:
    raise ValueError("El tamaño del vóxel debe ser finito y positivo")


def scene_model(seed=None):
    """Construye la misma escena para los dos ojos del par estéreo."""
    model = mj.MjModel.from_xml_path(str(ROOT / "simulacion/banco.xml"))
    if seed is not None:
        rng = np.random.default_rng(seed)
        for name in ("pieza_A", "pieza_B", "pieza_C"):
            model.geom(name).pos[:2] += rng.uniform(-0.045, 0.045, 2)
        model.light_diffuse[0] *= rng.uniform(0.65, 1.15)
    return model


def acquire(seed=None, *, angles=None):
    """Entrega RGB, Z axial, identidad visible y pose óptica por vista."""
    model = scene_model(seed)
    data = mj.MjData(model)
    with mj.Renderer(model, HEIGHT, WIDTH) as renderer:
        for angle in np.linspace(-0.85, 0.85, 9) if angles is None else angles:
            model.cam_pos[0] = [0.8 * np.sin(angle), -0.8 * np.cos(angle), 0.7]
            mj.mj_forward(model, data)
            renderer.update_scene(data, camera="sensor")
            rgb = renderer.render().copy()
            renderer.enable_depth_rendering()
            depth = renderer.render().copy()
            renderer.disable_depth_rendering()
            renderer.enable_segmentation_rendering()
            segmentation = renderer.render().copy()
            renderer.disable_segmentation_rendering()
            ids = np.where(
                segmentation[..., 1] == mj.mjtObj.mjOBJ_GEOM, segmentation[..., 0], -1
            )
            rotation = data.cam_xmat[0].reshape(3, 3) @ np.diag([1, -1, -1])
            yield rgb, depth, ids, rotation, data.cam_xpos[0].copy()


def backproject(depth, rotation, origin):
    """Retroproyecta centros de píxel al marco mundial de MuJoCo, en metros."""
    v, u = np.indices(depth.shape)
    f = HEIGHT / (2 * np.tan(np.deg2rad(23)))
    rays = np.stack(
        [(u - (WIDTH - 1) / 2) / f, (v - (HEIGHT - 1) / 2) / f, np.ones_like(v)], -1
    )
    return (depth[..., None] * rays) @ rotation.T + origin


def run():
    """Fusiona superficies visibles por instancia y conserva observaciones auditables."""
    dest = ROOT / "evidencia/multivista"
    dest.mkdir(exist_ok=True)
    clouds = []
    for i, (rgb, depth, ids, rotation, origin) in enumerate(acquire()):
        xyz = backproject(depth, rotation, origin)
        visible = ids > 0
        clouds.append(np.column_stack([xyz[visible], ids[visible]]))
        np.savez_compressed(
            dest / f"vista-{i}.npz",
            rgb=rgb,
            depth=depth,
            ids=ids,
            rotation=rotation,
            origin=origin,
        )
        if i == 4 and not cv2.imwrite(
            str(dest / "banco.png"), cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)
        ):
            raise OSError("No se pudo guardar la vista central")
    samples = np.vstack(clouds)
    keys = np.column_stack([np.floor(samples[:, :3] / VOXEL), samples[:, 3]]).astype(
        int
    )
    _, inverse = np.unique(keys, axis=0, return_inverse=True)
    counts = np.bincount(inverse)
    fused = np.column_stack(
        [np.bincount(inverse, weights=col) / counts for col in samples.T]
    )
    np.savetxt(
        dest / "mapa-referencia.csv",
        fused,
        delimiter=",",
        fmt=["%.6f"] * 3 + ["%.0f"],
        header="x_m,y_m,z_m,id",
        comments="",
    )
    print(f"{len(samples)} observaciones, {len(fused)} vóxeles de instancia")


if __name__ == "__main__":
    run()

"""Replica el estudio en las veinte escenas del protocolo reservado."""

import csv
import json
import math
import os
import platform
import tempfile
import time
from pathlib import Path

import numpy as np

from evaluar import evaluate
from multivista import ROOT, acquire


def peak_mib():
    """Máximo residente del proceso desde su inicio según el sistema operativo."""
    if os.name == "nt":
        import subprocess

        command = f"(Get-Process -Id {os.getpid()}).PeakWorkingSet64"
        return (
            int(
                subprocess.check_output(
                    ["powershell", "-NoProfile", "-Command", command]
                )
            )
            / 2**20
        )
    import resource

    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return peak / (2**20 if platform.system() == "Darwin" else 1024)


def save_scene(seed, dest, *, angles=None):
    """Archiva RGB, Z, identidad y pose de una escena del protocolo."""
    for i, (rgb, z, ids, r, t) in enumerate(acquire(seed, angles=angles)):
        np.savez(
            dest / f"vista-{i}.npz", rgb=rgb, depth=z, ids=ids, rotation=r, origin=t
        )


def main():
    """Guarda filas pareadas, memoria y estimación Wilson por escena."""
    out = ROOT / "evidencia"
    hits = 0
    elapsed = 0
    with (out / "escenas-reservadas.csv").open("w", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(
            [
                "semilla",
                "metodo",
                "pistas",
                "cambios",
                "ausencias",
                "precision",
                "completitud",
                "iou",
                "adquisicion_y_guardado_s",
                "evaluacion_s",
            ]
        )
        for seed in range(19000, 19020):
            with tempfile.TemporaryDirectory() as folder:
                dest = Path(folder)
                start = time.perf_counter()
                save_scene(seed, dest)
                acquisition = time.perf_counter() - start
                for oracle in (False, True):
                    start = time.perf_counter()
                    scores, _ = evaluate(0, 0, oracle, source=dest)
                    duration = time.perf_counter() - start
                    writer.writerow(
                        [
                            seed,
                            "oraculo" if oracle else "cromatico",
                            *scores,
                            acquisition,
                            duration,
                        ]
                    )
                    if oracle and scores[-1] != 1:
                        raise ValueError(f"Referencia incoherente en {seed}")
                    if not oracle:
                        hits += scores[:3] == (3, 0, 0)
                        elapsed += duration
    n, z = 20, 1.959963984540054
    p = hits / n
    center = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    result = {
        "escenas": n,
        "exitos": hits,
        "wilson95": [center - half, min(1, center + half)],
        "vistas_por_segundo_evaluacion": 180 / elapsed,
        "pico_residente_MiB": peak_mib(),
        "plataforma": platform.platform(),
        "python": platform.python_version(),
    }
    (out / "resumen-reservado.json").write_text(
        json.dumps(result, indent=2), encoding="utf-8"
    )
    print(result)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--escena", nargs=2, metavar=("SEMILLA", "CARPETA"))
    args = parser.parse_args()
    if args.escena:
        save_scene(int(args.escena[0]), Path(args.escena[1]))
    else:
        main()

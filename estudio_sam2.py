"""Contraste SAM 2 pareado en escenas reservadas con el renderizador de referencia."""

import argparse
import csv
import subprocess
import tempfile
from pathlib import Path

from comparar_sam2 import load_predictor, segment_scene
from evaluar import DEST, evaluate


def main(weights, renderer):
    """Cada escena se renderiza una vez; ambos métodos reciben el mismo RGB."""
    predictor = load_predictor(weights)
    script = Path(__file__).with_name("estudio.py")
    with (DEST.parent / "sam2-reservadas.csv").open("w", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(
            [
                "semilla",
                "modelo",
                "pistas",
                "cambios",
                "ausencias",
                "precision",
                "completitud",
                "iou",
            ]
        )
        for seed in range(19000, 19020):
            with tempfile.TemporaryDirectory() as folder:
                source = Path(folder)
                subprocess.run(
                    [renderer, str(script), "--escena", str(seed), folder], check=True
                )
                masks = segment_scene(predictor, source)
                for name, sequence in (("cromatica", None), ("sam2", masks)):
                    scores, _ = evaluate(0, 0, False, segments=sequence, source=source)
                    writer.writerow([seed, name, *scores])
                stream.flush()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkpoint", type=Path)
    parser.add_argument("python_render", type=Path)
    args = parser.parse_args()
    main(args.checkpoint, args.python_render)

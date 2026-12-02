"""Refina cada propuesta cromática con SAM 2.1 tiny y evalúa el mapa resultante."""

import argparse
import csv
import hashlib
from pathlib import Path

import numpy as np
import torch
from sam2.build_sam import build_sam2
from sam2.sam2_image_predictor import SAM2ImagePredictor

from evaluar import DEST, evaluate
from seguimiento import detections

CHECKSUM = "7402e0d864fa82708a20fbd15bc84245c2f26dff0eb43a4b5b93452deb34be69"


def load_predictor(weights):
    """Genera cajas con el comparador RGB; el predictor solo recibe RGB y la caja."""
    with weights.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != CHECKSUM:
            raise ValueError("Huella del checkpoint inesperada")
    device = "cuda" if torch.cuda.is_available() else "cpu"
    predictor = SAM2ImagePredictor(
        build_sam2("configs/sam2.1/sam2.1_hiera_t.yaml", str(weights), device=device)
    )
    return predictor


def segment_scene(predictor, source):
    """Refina propuestas RGB de una secuencia archivada."""
    masks = []
    with torch.inference_mode():
        for path in sorted(source.glob("vista-*.npz")):
            with np.load(path) as d:
                rgb = d["rgb"]
            predictor.set_image(rgb)
            frame = []
            for category, mask in detections(rgb):
                y, x = np.where(mask)
                box = np.array([x.min(), y.min(), x.max(), y.max()])
                pred, _, _ = predictor.predict(box=box, multimask_output=False)
                frame.append((category, pred[0].astype(bool)))
            masks.append(frame)
    return masks


def main(weights):
    """Ejecuta la comparación nominal sobre las vistas archivadas."""
    predictor = load_predictor(weights)
    masks = segment_scene(predictor, DEST)
    with (DEST / "sam2.csv").open("w", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(
            [
                "segmentacion",
                "pistas",
                "cambios",
                "ausencias",
                "precision",
                "completitud",
                "iou",
            ]
        )
        for name, sequence in (("cromatica", None), ("sam2_caja_cromatica", masks)):
            metrics, _ = evaluate(0, 0, False, segments=sequence)
            writer.writerow([name, *metrics])
    print(predictor.device)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkpoint", type=Path)
    main(parser.parse_args().checkpoint)

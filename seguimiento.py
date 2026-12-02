"""Segmentación por cromaticidad y asociación temporal por solapamiento de vóxeles."""

from dataclasses import dataclass, field

import cv2
import numpy as np

from multivista import CONFIG, VOXEL

CHANNEL_DELTA = CONFIG["segmentacion"]["diferencia_canal"]
MIN_PIXELS = CONFIG["segmentacion"]["area_minima_px"]
MIN_OVERLAP = CONFIG["asociacion"]["solapamiento_minimo"]
if not (0 < MIN_OVERLAP <= 1 and 0 < MIN_PIXELS and 0 <= CHANNEL_DELTA < 255):
    raise ValueError("Los umbrales de segmentación o asociación están fuera de rango")


def detections(rgb):
    """Extrae componentes conexos de los dos materiales cromáticos del banco."""
    r, g, b = rgb.astype(np.int16).transpose(2, 0, 1)
    for category, binary in enumerate(
        (
            (r - g > CHANNEL_DELTA) & (r - b > CHANNEL_DELTA),
            (g - r > CHANNEL_DELTA) & (b - r > CHANNEL_DELTA),
        ),
        1,
    ):
        count, labels, stats, _ = cv2.connectedComponentsWithStats(
            binary.astype("uint8")
        )
        for component in range(1, count):
            if stats[component, cv2.CC_STAT_AREA] >= MIN_PIXELS:
                yield category, labels == component


@dataclass
class Track:
    """Superficie acumulada de una instancia en el marco común."""

    category: int
    cells: set = field(default_factory=set)


def associate(tracks, observations):
    """Asigna una detección como máximo por pista y vista, con orden estable de desempate."""
    candidates = []
    for j, (category, cells) in enumerate(observations):
        for i, track in enumerate(tracks):
            if category == track.category:
                score = len(track.cells & cells) / max(1, len(cells))
                if score >= MIN_OVERLAP:
                    candidates.append((-score, i, j))
    result = {}
    used = set()
    for _, i, j in sorted(candidates):
        if i not in used and j not in result:
            result[j] = i
            used.add(i)
    for j, (category, cells) in enumerate(observations):
        if j not in result:
            result[j] = len(tracks)
            tracks.append(Track(category))
        tracks[result[j]].cells.update(cells)
    return [result[j] + 1 for j in range(len(observations))]


def voxelize(points):
    """Índices enteros de vóxeles ocupados, con origen fijo en el banco."""
    return set(map(tuple, np.unique(np.floor(points / VOXEL).astype(int), axis=0)))

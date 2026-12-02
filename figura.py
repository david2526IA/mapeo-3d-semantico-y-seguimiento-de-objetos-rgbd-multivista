"""Genera la figura pareada de IoU directamente desde las veinte escenas reservadas."""

import csv
from collections import defaultdict

from multivista import ROOT


def main():
    """Una línea une las dos observaciones de la misma escena."""
    paired = defaultdict(dict)
    out = ROOT / "evidencia"
    with (out / "sam2-reservadas.csv").open() as stream:
        for row in csv.DictReader(stream):
            paired[row["semilla"]][row["modelo"]] = float(row["iou"])
    if len(paired) != 20 or any(
        set(pair) != {"cromatica", "sam2"} for pair in paired.values()
    ):
        raise ValueError("Se esperaban veinte pares completos")
    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="760" height="420" viewBox="0 0 760 420" font-family="sans-serif"><title>IoU geométrica por escena y método</title><rect width="100%" height="100%" fill="#fafbf8"/>',
        '<text x="35" y="40" font-size="24">IoU geométrica en 20 escenas reservadas</text>',
        '<text x="35" y="66" font-size="15">Cada línea une las dos mediciones de una escena simulada.</text>',
    ]

    def y(value):
        return 355 - (value - 0.75) * 1100

    for tick in (0.75, 0.8, 0.85, 0.9, 0.95):
        level = y(tick)
        svg.append(
            f'<path d="M95 {level}h610" stroke="#d4dcd7"/><text x="42" y="{level + 5}">{tick:.2f}</text>'
        )
    for values in paired.values():
        a, b = y(values["cromatica"]), y(values["sam2"])
        svg.append(
            f'<path d="M200 {a}L600 {b}" stroke="#728d89" opacity=".6"/><circle cx="200" cy="{a}" r="4" fill="#aa532b"/><circle cx="600" cy="{b}" r="4" fill="#146855"/>'
        )
    svg.append(
        '<g text-anchor="middle" font-size="16"><text x="200" y="390">Cromática</text><text x="600" y="390">Cajas cromáticas + SAM 2</text></g></svg>'
    )
    (out / "comparacion-reservada.svg").write_text("\n".join(svg), encoding="utf-8")


if __name__ == "__main__":
    main()

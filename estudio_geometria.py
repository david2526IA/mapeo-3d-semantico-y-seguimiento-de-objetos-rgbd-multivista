"""Replica las comparaciones de geometría sobre las veinte disposiciones reservadas."""

import csv
from pathlib import Path
from tempfile import TemporaryDirectory

import estereo
import icp
import odometria
from estudio import save_scene
from multivista import ROOT

REPORTS = (
    "odometria",
    "error-icp",
    "estereo",
    "mapa-odometria",
    "mapa-icp",
    "mapa-estereo",
)


def main():
    """Conserva cada medición con su semilla, incluidos los resultados desfavorables."""
    rows = {report: [] for report in REPORTS}
    for seed in range(19000, 19020):
        with TemporaryDirectory() as folder:
            dest = Path(folder)
            save_scene(seed, dest)
            odometria.main(dest)
            icp.main(dest)
            estereo.main(dest, seed=seed)
            for report in REPORTS:
                with (dest / f"{report}.csv").open() as stream:
                    rows[report].extend(
                        {"semilla": seed, **row} for row in csv.DictReader(stream)
                    )
    for report, observations in rows.items():
        path = ROOT / "evidencia" / f"reservadas-{report}.csv"
        with path.open("w", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(observations[0]))
            writer.writeheader()
            writer.writerows(observations)


if __name__ == "__main__":
    main()

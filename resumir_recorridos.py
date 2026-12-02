"""Resume el lote de recorridos y verifica su cobertura antes de publicar."""

import csv
import json
from collections import defaultdict
from statistics import mean

from recorridos import OUT, ROUTES, rows


def main():
    """Genera una tabla por ruta y método y documenta el caso del panel."""
    groups = defaultdict(list)
    for row in rows(OUT, "recorridos"):
        groups[row["recorrido"], row["metodo"]].append(row)
    result = []
    for route in ROUTES:
        baseline = groups[route, "estereo_conocida"]
        if {int(row["semilla"]) for row in baseline} != set(range(19000, 19020)) or len(
            baseline
        ) != 20:
            raise ValueError(f"Lote incompleto en {route}")
        for (name, method), observations in groups.items():
            if name != route:
                continue
            valid = [row for row in observations if row["estado"] == "ok"]
            result.append(
                {
                    "recorrido": route,
                    "metodo": method,
                    "completadas": len(valid),
                    "sin_resultado": 20 - len(valid),
                    "iou_media": mean(float(row["iou"]) for row in valid)
                    if valid
                    else "",
                    "identidades_estables": sum(
                        (r["pistas"], r["cambios"], r["ausencias"]) == ("3", "0", "0")
                        for r in valid
                    ),
                }
            )
    with (OUT / "resumen-recorridos.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(result[0]))
        writer.writeheader()
        writer.writerows(result)
    detail = [row for row in rows(OUT, "fallos-por-pieza") if row["mae_mm"]]
    worst = max(detail, key=lambda row: float(row["mae_mm"]))
    sensitivity = {
        size: mean(
            float(row["iou_con_mascara_exacta"])
            for row in detail
            if row["voxel_mm"] == size
        )
        for size in ("4", "8", "16")
    }
    info = {
        "caso_panel": {
            k: worst[k]
            for k in (
                "semilla",
                "recorrido",
                "vista",
                "pieza",
                "mae_mm",
                "pixeles",
                "validos",
            )
        },
        "iou_media_por_voxel_mm": sensitivity,
    }
    (OUT / "resumen-fallos.json").write_text(
        json.dumps(info, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(info, indent=2))


if __name__ == "__main__":
    main()

"""Prueba HTTP y captura de la consola real con un historial temporal."""

import argparse
import json
import socket
import subprocess
import tempfile
import threading
import time
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

import numpy as np
import uvicorn

from consola import ROOT, create_app
from evaluar import evaluate
from multivista import acquire

MIN_IOU_NOMINAL = 0.80
TOLERANCIA_IOU = 1e-8


def referencia_nominal(destino: Path) -> float:
    """Evalúa fuera de la consola las observaciones del renderizador de esta ejecución."""
    destino.mkdir()
    for i, (rgb, depth, ids, rotation, origin) in enumerate(acquire()):
        np.savez(
            destino / f"vista-{i}.npz",
            rgb=rgb,
            depth=depth,
            ids=ids,
            rotation=rotation,
            origin=origin,
        )
    metricas, _ = evaluate(0, 0, False, source=destino)
    assert metricas[0] == 3, f"Pistas de referencia inesperadas: {metricas[0]}"
    return metricas[-1]


def verify(browser):
    """Ejecuta una parada y dos trayectorias, comprueba los resultados y guarda capturas."""
    with tempfile.TemporaryDirectory() as temp, socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        url = f"http://127.0.0.1:{sock.getsockname()[1]}"
        server = uvicorn.Server(
            uvicorn.Config(create_app(Path(temp)), log_level="warning")
        )
        worker = threading.Thread(target=server.run, kwargs={"sockets": [sock]})
        iou_nominal = referencia_nominal(Path(temp) / "nominal")
        assert iou_nominal >= MIN_IOU_NOMINAL, (
            f"IoU de referencia {iou_nominal:.6f} por debajo de {MIN_IOU_NOMINAL:.2f}"
        )
        worker.start()

        def api(path, method="GET"):
            with urlopen(Request(url + path, method=method), timeout=10) as response:
                return json.load(response)

        def wait(predicate):
            limit = time.monotonic() + 15
            while time.monotonic() < limit:
                state = api("/estado")
                if predicate(state):
                    return state
                time.sleep(0.1)
            raise TimeoutError("La trayectoria no alcanzó el estado esperado")

        try:
            for _ in range(100):
                if server.started:
                    break
                time.sleep(0.05)
            for scene, method, stop in (
                ("19000", "Oráculo", True),
                ("19019", "Oráculo", False),
                ("Nominal", "Cromático", False),
            ):
                api(
                    "/iniciar?" + urlencode({"escena": scene, "metodo": method}), "POST"
                )
                if stop:
                    wait(lambda s: s["vista"] >= 1)
                    api("/detener", "POST")
                result = wait(lambda s: not s["activa"])
                if stop:
                    assert result["estado"] == "Detenida" and result["vista"] < 9
                else:
                    assert (
                        result["estado"] == "Completada"
                        and result["vista"] == 9
                        and result["pistas"] == 3
                    )
                    esperada = 1.0 if method == "Oráculo" else iou_nominal
                    assert len(result["iou"]) == 9
                    assert abs(result["iou_actual"] - esperada) < TOLERANCIA_IOU, (
                        f"{scene} / {method}: IoU {result['iou_actual']:.8f}, "
                        f"esperada {esperada:.8f} con este renderizador"
                    )
                    print(f"{scene} / {method}: IoU {result['iou_actual']:.6f}.")
            assert [fila["estado"] for fila in result["historial"]] == [
                "Completada",
                "Completada",
                "Detenida",
            ]
            if browser:
                for name, width, height in (
                    ("escritorio", 1440, 1140),
                    ("movil", 412, 1080),
                ):
                    subprocess.run(
                        [
                            str(browser),
                            "--headless",
                            "--disable-gpu",
                            "--no-first-run",
                            "--hide-scrollbars",
                            "--virtual-time-budget=1500",
                            f"--user-data-dir={Path(temp) / name}",
                            f"--window-size={width},{height}",
                            f"--screenshot={ROOT / 'evidencia' / ('consola-' + name + '.png')}",
                            url,
                        ],
                        check=True,
                        timeout=40,
                    )
            print("HTTP: parada, dos trayectorias, historial y métricas verificados.")
        finally:
            server.should_exit = True
            worker.join(timeout=10)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--browser", type=Path)
    verify(parser.parse_args().browser)

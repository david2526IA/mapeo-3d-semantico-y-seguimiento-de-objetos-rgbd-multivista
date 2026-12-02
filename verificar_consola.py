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

import uvicorn

from consola import ROOT, create_app


def verify(browser):
    """Ejecuta una parada y dos trayectorias, comprueba los resultados y guarda capturas."""
    with tempfile.TemporaryDirectory() as temp, socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        url = f"http://127.0.0.1:{sock.getsockname()[1]}"
        server = uvicorn.Server(
            uvicorn.Config(create_app(Path(temp)), log_level="warning")
        )
        worker = threading.Thread(target=server.run, kwargs={"sockets": [sock]})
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
                    assert (
                        abs(
                            result["iou_actual"]
                            - (1 if method == "Oráculo" else 0.8373205741626795)
                        )
                        < 1e-8
                    )
            assert len(result["historial"]) == 3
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

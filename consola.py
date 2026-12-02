"""Consola local del banco RGB-D con ejecución serial del simulador."""

import base64
import json
import threading
from collections import deque
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal

import cv2
import numpy as np
import uvicorn
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse
from starlette.middleware.trustedhost import TrustedHostMiddleware

from multivista import ROOT, VOXEL, acquire, backproject
from seguimiento import associate, detections, voxelize


class Session:
    """Conserva una sola trayectoria en vuelo y persiste el historial al terminar."""

    def __init__(self, directory: Path):
        self.lock = threading.Lock()
        self.stop = threading.Event()
        self.file = directory / "historial.jsonl"
        self.history = deque(maxlen=12)
        if self.file.exists():
            for line in self.file.read_text(encoding="utf-8").splitlines():
                try:
                    self.history.append(json.loads(line))
                except ValueError:
                    continue
        self.state = {
            "estado": "En espera",
            "vista": 0,
            "pistas": 0,
            "voxeles": 0,
            "iou": [],
            "nube": [],
        }
        self.busy = False

    def start(self, seed, method):
        with self.lock:
            if self.busy:
                raise HTTPException(409, "Ya hay una trayectoria en curso")
            self.stop.clear()
            self.state = {
                "estado": "Adquiriendo",
                "vista": 0,
                "pistas": 0,
                "voxeles": 0,
                "iou": [],
                "nube": [],
                "semilla": seed,
                "metodo": method,
            }
            self.busy = True
            threading.Thread(target=self.run, args=(seed, method), daemon=True).start()

    def run(self, seed, method):
        tracks, reference = [], set()
        status = "Completada"
        try:
            for index, (rgb, z, ids, r, t) in enumerate(acquire(seed)):
                if self.stop.is_set():
                    status = "Detenida"
                    break
                xyz = backproject(z, r, t)
                reference.update(voxelize(xyz[ids > 0]))
                masks = (
                    list(detections(rgb))
                    if method == "Cromático"
                    else [
                        (1 if k < 3 else 2, ids == k)
                        for k in (1, 2, 3)
                        if (ids == k).any()
                    ]
                )
                observations = [(cat, voxelize(xyz[mask])) for cat, mask in masks]
                labels = associate(tracks, observations)
                image = cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)
                for (_, mask), label in zip(masks, labels, strict=True):
                    y, x = np.mean(np.where(mask), axis=1).astype(int)
                    cv2.putText(
                        image,
                        str(label),
                        (x, y),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        0.55,
                        (255, 255, 255),
                        2,
                    )
                actual = set().union(*(track.cells for track in tracks))
                cloud = [
                    [*(((np.array(cell) + 0.5) * VOXEL).round(4).tolist()), i]
                    for i, track in enumerate(tracks)
                    for cell in sorted(track.cells)[::3]
                ]
                ok, png = cv2.imencode(".png", image)
                if not ok:
                    raise RuntimeError("Falló la codificación de la vista")
                with self.lock:
                    self.state.update(
                        vista=index + 1,
                        pistas=len(tracks),
                        voxeles=len(actual),
                        nube=cloud,
                        imagen="data:image/png;base64,"
                        + base64.b64encode(png).decode("ascii"),
                    )
                    self.state["iou"].append(
                        len(actual & reference) / len(actual | reference)
                    )
                if index < 8 and self.stop.wait(0.35):
                    status = "Detenida"
                    break
        except (RuntimeError, ValueError, OSError, cv2.error) as exc:
            status = f"Error: {exc}"
        finally:
            with self.lock:
                row = {
                    "fecha": datetime.now(UTC).isoformat(timespec="seconds"),
                    "estado": status,
                    "vista": self.state["vista"],
                    "metodo": method,
                    "semilla": seed,
                }
                self.history.append(row)
                self.state["estado"] = status
                try:
                    self.file.parent.mkdir(parents=True, exist_ok=True)
                    with self.file.open("a", encoding="utf-8") as stream:
                        stream.write(json.dumps(row) + "\n")
                except OSError as exc:
                    self.state["estado"] = (
                        f"{status}. Error al guardar historial: {exc}"
                    )
                self.busy = False


def create_app(directory: Path):
    app = FastAPI(docs_url=None, redoc_url=None)
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost"])
    session = Session(directory)

    @app.middleware("http")
    async def local_controls(request: Request, call_next):
        """Acepta controles del navegador solo desde el mismo origen local."""
        origin = request.headers.get("origin")
        if (
            request.method == "POST"
            and origin
            and origin != str(request.base_url).rstrip("/")
        ):
            return JSONResponse(
                {"detail": "Origen de control no permitido"}, status_code=403
            )
        return await call_next(request)

    @app.get("/")
    def console():
        return FileResponse(ROOT / "interfaz/index.html")

    @app.get("/banco.png")
    def preview():
        return FileResponse(ROOT / "evidencia/multivista/banco.png")

    @app.get("/estado")
    def state():
        with session.lock:
            return dict(
                **session.state,
                iou_actual=session.state["iou"][-1] if session.state["iou"] else None,
                activa=session.busy,
                historial=list(reversed(session.history)),
            )

    @app.post("/iniciar")
    def start(
        escena: Literal["Nominal", "19000", "19019"],
        metodo: Literal["Cromático", "Oráculo"],
    ):
        session.start(None if escena == "Nominal" else int(escena), metodo)
        return {"aceptada": True}

    @app.post("/detener")
    def stop():
        with session.lock:
            if session.busy:
                session.stop.set()
        return {"aceptada": True}

    return app


if __name__ == "__main__":
    uvicorn.run(create_app(ROOT / "salidas"), host="127.0.0.1", port=8019)

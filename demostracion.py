"""Monta un vídeo H.264 con las observaciones archivadas y el CAD renderizado."""

import subprocess
from pathlib import Path

import cv2
import numpy as np

OUT = Path(__file__).parent / "evidencia"


def main():
    """Compone cada lámina en memoria y la envía a FFmpeg como vídeo BGR."""
    shots = [
        (
            OUT / "soporte-cycles.png",
            "Soporte RGB-D",
            "Render Cycles del CAD conceptual",
            150,
        )
    ]
    shots.extend(
        (
            OUT / f"multivista/seguimiento-{i}.png",
            f"Vista {i + 1} de 9",
            "MuJoCo | asociacion por solapamiento 3D",
            75,
        )
        for i in range(9)
    )
    shots.append(
        (
            OUT / "rgb-profundidad-clases.png",
            "Banco analitico RGB-D",
            "RGB sintetico | profundidad | clasificacion",
            150,
        )
    )
    shots.append(
        (
            OUT / "fallo-estereo.png",
            "Donde falla la profundidad estereo",
            "Arco amplio | bloque 2 | error absoluto medio: 108 mm",
            240,
        )
    )
    args = [
        "ffmpeg",
        "-v",
        "error",
        "-y",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "bgr24",
        "-s",
        "1920x1080",
        "-r",
        "30",
        "-i",
        "-",
        "-c:v",
        "libx264",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(OUT / "demostracion.mp4"),
    ]
    with subprocess.Popen(args, stdin=subprocess.PIPE) as encoder:
        for path, title, caption, count in shots:
            image = cv2.imread(str(path))
            h, w = image.shape[:2]
            scale = min(1840 / w, 850 / h)
            image = cv2.resize(image, (round(w * scale), round(h * scale)))
            h, w = image.shape[:2]
            canvas = np.full((1080, 1920, 3), 27, np.uint8)
            x, y = (1920 - w) // 2, 20 + (850 - h) // 2
            canvas[y : y + h, x : x + w] = image
            cv2.putText(
                canvas,
                title,
                (64, 945),
                cv2.FONT_HERSHEY_SIMPLEX,
                2.0,
                (240, 240, 240),
                2,
                cv2.LINE_AA,
            )
            cv2.putText(
                canvas,
                caption,
                (64, 1020),
                cv2.FONT_HERSHEY_SIMPLEX,
                1.15,
                (200, 210, 210),
                1,
                cv2.LINE_AA,
            )
            encoded = canvas.tobytes()
            for _ in range(count):
                encoder.stdin.write(encoded)
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("Falló FFmpeg")


if __name__ == "__main__":
    main()

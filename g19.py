"""Órdenes de G19. Cada etapa conserva su intérprete y dependencias propios."""

import argparse
import subprocess
import sys
from pathlib import Path

COMMANDS = {
    "servir": "consola",
    "banco": "banco",
    "adquirir": "multivista",
    "evaluar": "evaluar",
    "icp": "icp",
    "odometria": "odometria",
    "estereo": "estereo",
    "sam2": "comparar_sam2",
    "estudio": "estudio",
    "estudio-sam2": "estudio_sam2",
    "video": "demostracion",
    "publicar-ros": "publicar_ros",
    "verificar-ros": "verificar_ros",
}


def main():
    """Delega sin shell y conserva el código de salida de la etapa."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("orden", choices=COMMANDS)
    parser.add_argument("argumentos", nargs=argparse.REMAINDER)
    args = parser.parse_args()
    script = Path(__file__).with_name(COMMANDS[args.orden] + ".py")
    return subprocess.call([sys.executable, str(script), *args.argumentos])


if __name__ == "__main__":
    sys.exit(main())

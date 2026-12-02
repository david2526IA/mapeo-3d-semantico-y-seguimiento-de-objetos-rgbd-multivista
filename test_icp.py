"""Comprueba estabilidad y degeneración del registro geométrico."""

import unittest

import numpy as np

from evaluar import DEST
from icp import refine


class RegistroTests(unittest.TestCase):
    def test_identidad(self):
        with np.load(DEST / "vista-1.npz") as data:
            depth = data["depth"]
        np.testing.assert_allclose(
            refine(depth, depth, np.eye(4)), np.eye(4), atol=1e-8
        )

    def test_plano_unico_conserva_inicial(self):
        depth = np.ones((240, 320))
        initial = np.eye(4)
        initial[0, 3] = 0.002
        np.testing.assert_allclose(refine(depth, depth, initial), initial)

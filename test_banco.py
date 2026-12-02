"""Pruebas de geometría, clasificación y formato de intercambio."""

import unittest

import numpy as np

from banco import COLORS, OUT, RAYS, F, H, U, V, W, capture, classify


class BancoTests(unittest.TestCase):
    def test_reproyeccion(self):
        _, z, _, _ = capture(2)
        points = RAYS * z[..., None]
        valid = np.isfinite(z)
        for axis, pixels, length in ((0, U, W), (1, V, H)):
            recovered = (
                F * points[..., axis][valid] / points[..., 2][valid] + (length - 1) / 2
            )
            np.testing.assert_allclose(recovered, pixels[valid], atol=1e-10)

    def test_prototipos(self):
        np.testing.assert_array_equal(classify(COLORS[None]), [[0, 1, 2]])

    def test_plano_y_oclusiones(self):
        _, _, depth, labels = capture(3)
        self.assertTrue(np.all(depth[labels == 0] == 1.65))
        self.assertLess(depth[labels != 0].max(), 1.65)

    def test_nube_exportada(self):
        with (OUT / "escena.ply").open() as stream:
            header = list(iter(stream.readline, "end_header\n"))
            count = int(
                next(
                    line.split()[-1]
                    for line in header
                    if line.startswith("element vertex")
                )
            )
            points = np.loadtxt(stream)
        self.assertEqual(points.shape, (count, 7))
        self.assertTrue(np.isfinite(points).all())
        self.assertEqual(count, np.isfinite(capture(0)[1]).sum())

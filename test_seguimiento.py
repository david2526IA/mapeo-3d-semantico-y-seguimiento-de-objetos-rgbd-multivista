"""Pruebas de asociación, exclusividad y controles positivos del experimento."""

import unittest

from evaluar import evaluate
from seguimiento import associate


class AsociacionTests(unittest.TestCase):
    def test_invariante_al_orden(self):
        tracks = []
        a, b = {(1, 1, 1)}, {(8, 9, 10)}
        self.assertEqual(associate(tracks, [(1, a), (1, b)]), [1, 2])
        self.assertEqual(associate(tracks, [(1, b), (1, a)]), [2, 1])

    def test_colision_y_categoria(self):
        tracks = []
        cell = {(0, 0, 0)}
        associate(tracks, [(1, cell)])
        labels = associate(tracks, [(1, cell), (1, cell), (2, cell)])
        self.assertEqual(labels, [1, 2, 3])

    def test_vista_vacia(self):
        tracks = []
        associate(tracks, [(1, {(0, 0, 0)})])
        self.assertEqual(associate(tracks, []), [])
        self.assertEqual(len(tracks), 1)

    def test_oraculo(self):
        metrics, frames = evaluate(0, 0, True)
        self.assertEqual(metrics, (3, 0, 0, 1, 1, 1))
        self.assertEqual(len(frames), 9)

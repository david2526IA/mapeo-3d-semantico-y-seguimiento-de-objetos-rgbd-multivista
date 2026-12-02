"""Construye en mm un soporte de cámara de sobremesa y verifica sólidos reimportados."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(sys.executable).parent))
import FreeCAD as App
import MeshPart
import Part

V = App.Vector
OUT = Path(__file__).resolve().parent
doc = App.newDocument("G19")
base = Part.makeBox(100, 80, 8, V(-50, -40, 0))
for x in (-38, 38):
    for y in (-28, 28):
        base = base.cut(Part.makeCylinder(3.3, 10, V(x, y, -1)))
post = Part.makeBox(24, 24, 160, V(-12, -12, 8))
plate = Part.makeBox(84, 8, 50, V(-42, -20, 118))
for x in (-30, 30):
    for z in (130, 156):
        plate = plate.cut(Part.makeCylinder(2.25, 10, V(x, -21, z), V(0, 1, 0)))
# Dos M4 por interfaz. Los agujeros roscados se representan por el taladro previo.
# Los alojamientos inferiores permiten apoyar la base sin cabezas sobresalientes.
for x in (-6, 6):
    base = base.cut(Part.makeCylinder(2.25, 8, V(x, 0, 0)))
    base = base.cut(Part.makeCylinder(3.75, 4.5, V(x, 0, 0)))
    post = post.cut(Part.makeCylinder(1.65, 16, V(x, 0, 8)))
for z in (130, 156):
    plate = plate.cut(Part.makeCylinder(2.25, 8, V(0, -20, z), V(0, 1, 0)))
    plate = plate.cut(Part.makeCylinder(3.75, 4.5, V(0, -20, z), V(0, 1, 0)))
    post = post.cut(Part.makeCylinder(1.65, 16, V(0, -12, z), V(0, 1, 0)))

# Comprueba los volúmenes de paso, asiento y taladro previo para cada tornillo.
for start, axis in [(V(x, 0, 0), V(0, 0, 1)) for x in (-6, 6)] + [
    (V(0, -20, z), V(0, 1, 0)) for z in (130, 156)
]:
    through = base if axis.z else plate
    assert through.common(Part.makeCylinder(2.24, 8, start, axis)).Volume < 1e-6
    assert through.common(Part.makeCylinder(3.74, 4.5, start, axis)).Volume < 1e-6
    assert (
        post.common(Part.makeCylinder(1.64, 16, start + axis * 8, axis)).Volume < 1e-6
    )
for first, second in ((base, post), (post, plate), (base, plate)):
    assert first.common(second).Volume < 1e-6
parts = []
for name, shape in (("Base", base), ("Columna", post), ("Placa", plate)):
    assert shape.isValid() and len(shape.Solids) == 1
    obj = doc.addObject("Part::Feature", name)
    obj.Shape = shape
    parts.append(obj)
    MeshPart.meshFromShape(
        Shape=shape, LinearDeflection=0.08, AngularDeflection=0.15, Relative=False
    ).write(str(OUT / (name + ".stl")))
doc.recompute()
doc.saveAs(str(OUT / "soporte.FCStd"))
Part.export(parts, str(OUT / "soporte.step"))
restored = Part.read(str(OUT / "soporte.step"))
assert restored.isValid() and len(restored.Solids) == 3
assert abs(restored.Volume - sum(p.Shape.Volume for p in parts)) < 0.01
print("STEP verificado: tres sólidos, volumen mm3", restored.Volume)

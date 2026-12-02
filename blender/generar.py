"""Monta la escena de producto a escala métrica desde las piezas STL de FreeCAD."""

import math
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.unit_settings.system = "METRIC"


def material(name, color, metal, rough):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1)
    mat.use_nodes = True
    shader = mat.node_tree.nodes.get("Principled BSDF")
    for key, value in (
        ("Base Color", (*color, 1)),
        ("Metallic", metal),
        ("Roughness", rough),
    ):
        shader.inputs[key].default_value = value
    return mat


metal = material("Aluminio satinado", (0.42, 0.49, 0.56), 0.79, 0.29)
dark = material("Anodizado grafito", (0.055, 0.072, 0.089), 0.75, 0.32)
glass = material("Vidrio óptico ilustrativo", (0.015, 0.055, 0.095), 0.72, 0.12)
for name, mat in (("Base", dark), ("Columna", metal), ("Placa", dark)):
    bpy.ops.wm.stl_import(
        filepath=str(ROOT / "cad" / (name + ".stl")), global_scale=0.001
    )
    obj = bpy.context.object
    obj.data.materials.append(mat)
    bevel = obj.modifiers.new("Aristas de presentación", "BEVEL")
    bevel.width, bevel.segments = 0.00055, 3
    obj.modifiers.new("Normales", "WEIGHTED_NORMAL")

bpy.ops.mesh.primitive_cube_add(size=1, location=(0, -0.035, 0.144))
sensor = bpy.context.object
sensor.name = "Envolvente RGB-D conceptual"
sensor.dimensions = (0.097, 0.029, 0.045)
bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
sensor.data.materials.append(dark)
b = sensor.modifiers.new("Cantos", "BEVEL")
b.width, b.segments = 0.005, 6
sensor.modifiers.new("Normales", "WEIGHTED_NORMAL")
for x, r in ((-0.032, 0.008), (0, 0.006), (0.032, 0.008)):
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=64,
        radius=r,
        depth=0.003,
        location=(x, -0.05, 0.144),
        rotation=(math.pi / 2, 0, 0),
    )
    bpy.context.object.data.materials.append(glass)
bpy.ops.mesh.primitive_plane_add(size=20, location=(0, 0, -0.0002))
bpy.context.object.data.materials.append(
    material("Mesa", (0.13, 0.16, 0.18), 0.1, 0.56)
)
target = Vector((0, 0, 0.082))
for pos, power, size in (
    ((-0.28, -0.35, 0.46), 8, 0.28),
    ((0.3, 0.16, 0.39), 12, 0.22),
    ((0.29, -0.25, 0.18), 4, 0.20),
):
    bpy.ops.object.light_add(type="AREA", location=pos)
    lamp = bpy.context.object
    lamp.rotation_euler = (target - lamp.location).to_track_quat("-Z", "Y").to_euler()
    lamp.data.energy, lamp.data.size = power, size
bpy.ops.object.camera_add(location=(0.235, -0.34, 0.235))
scene.camera = bpy.context.object
scene.camera.rotation_euler = (
    (target - scene.camera.location).to_track_quat("-Z", "Y").to_euler()
)
scene.camera.data.type = "ORTHO"
scene.camera.data.ortho_scale = 0.41
scene.render.engine = "CYCLES"
scene.cycles.samples = 20
scene.cycles.use_denoising = True
(
    scene.render.resolution_x,
    scene.render.resolution_y,
    scene.render.resolution_percentage,
) = 1920, 1080, 100
scene.render.filepath = "//../evidencia/soporte-cycles.png"
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT / "blender/estacion.blend"))
bpy.ops.render.render(write_still=True)

"""Photograph a 3D scan of a skull from many sides on an empty ground. Needs Blender as a Python package (pip install bpy).

python scan.py MODEL.glb FOLDER VIEWS SEED [LONG] [SAMPLES]

Writes FOLDER/00.png and so on, tightly framed with a clear ground, and FOLDER/views.json with the direction of every view in the frame of the model and the size of the model in its own unit.
Directions cover the whole sphere evenly. Distance, roll, light and gloss change from picture to picture as they do between people with a phone.
The arithmetic is kept apart from Blender so that it can be tested without it.
"""

import json
import math
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

BONE = (
    (0.62, 0.53, 0.40),
    (0.86, 0.82, 0.74),
)  # darkest and lightest bone of a scan that has no colour of its own


def around(n, rng):
    """n directions spread evenly over the sphere, turned at random as a whole."""
    k = np.arange(n) + 0.5
    height, turn = 1 - 2 * k / n, math.pi * (1 + 5**0.5) * k
    flat = np.sqrt(1 - height**2)
    q, r = np.linalg.qr(rng.normal(size=(3, 3)))
    return (
        np.stack([flat * np.cos(turn), flat * np.sin(turn), height], 1)
        @ (q * np.sign(np.diag(r))).T
    )


def camera(towards, distance, roll):
    """Place and turning matrix of a camera that looks at the middle from this direction. It looks along its own -z."""
    z = np.asarray(towards, float) / np.linalg.norm(towards)
    x = np.cross((0.0, 0.0, 1.0) if abs(z[2]) < 0.95 else (0.0, 1.0, 0.0), z)
    x /= np.linalg.norm(x)
    y = np.cross(z, x)
    x, y = x * math.cos(roll) + y * math.sin(roll), y * math.cos(roll) - x * math.sin(roll)
    return z * distance, np.stack([x, y, z], 1)


def framed(points, place, turned, long, margin=0.03):
    """Lens for a 36 mm sensor, shift and picture size that hold all points with a little margin."""
    seen = (points - place) @ turned
    flat = seen[:, :2] / -seen[:, 2:]
    low, high = flat.min(0), flat.max(0)
    wide = (high - low) * (1 + 2 * margin)
    lens = 36 / wide.max()
    size = np.maximum(np.round(long * wide / wide.max()), 16).astype(int)
    return lens, (low + high) / 2 * lens / 36, size


SIDES = ("above", "below", "side")
STEEP = math.sin(math.radians(40))  # a skull seen from higher than this shows its top


def upright(towards, chance, candidates=3000):
    """Which way is up for a skull, voted by all its pictures, and the side that each of them shows.

    towards holds the direction of every camera, chance how much every picture looks like SIDES on its own.
    Also gives how much better the choice explains the pictures than an average one, per picture.
    """
    towards, chance = np.asarray(towards, float), np.log(np.asarray(chance, float).clip(1e-3))
    ups = around(candidates, np.random.default_rng(0))
    high = towards @ ups.T
    which = np.where(high > STEEP, 0, np.where(high < -STEEP, 1, 2))
    votes = np.take_along_axis(chance, which, 1).mean(0)
    best = int(votes.argmax())
    return ups[best], [SIDES[k] for k in which[:, best]], float(votes[best] - votes.mean())


def light(rng):
    """Even light from all around, a lamp and where it stands beside the camera. Together they never burn out white bone."""
    whole, even = rng.uniform(0.7, 1.05), rng.uniform(0.15, 0.65)
    flash = rng.random() < 0.15
    aside = rng.uniform(0, 0.15) if flash else rng.uniform(0.3, 1.4)  # radians from the camera
    return dict(
        world=whole * even, lamp=math.pi * whole * (1 - even), aside=aside, turn=rng.uniform(0, 2 * math.pi),
        soft=math.radians(rng.uniform(1, 45)), warm=rng.uniform(-0.08, 0.08),
    )  # fmt: skip


def painted(old, bone, rough, mesh):
    """A plain material with the colour of the scan, whatever way of shading its maker had chosen."""
    import bpy

    new = bpy.data.materials.new("bone")
    new.use_nodes = True
    tree = new.node_tree
    skin = next(n for n in tree.nodes if n.type == "BSDF_PRINCIPLED")
    skin.inputs["Roughness"].default_value, skin.inputs["Metallic"].default_value = rough, 0.0
    pictures = [
        n
        for n in (old.node_tree.nodes if old and old.node_tree else ())
        if n.type == "TEX_IMAGE" and n.image
    ]
    colour = [n for n in pictures if n.image.colorspace_settings.name == "sRGB"]
    relief = [
        n
        for n in pictures
        if any(x.to_node.type == "NORMAL_MAP" for o in n.outputs for x in o.links)
    ]
    if colour:
        n = tree.nodes.new("ShaderNodeTexImage")
        n.image = colour[0].image
        tree.links.new(n.outputs["Color"], skin.inputs["Base Color"])
    elif mesh.color_attributes:
        n = tree.nodes.new("ShaderNodeVertexColor")
        n.layer_name = mesh.color_attributes[0].name
        tree.links.new(n.outputs["Color"], skin.inputs["Base Color"])
    else:
        noise, ramp = tree.nodes.new("ShaderNodeTexNoise"), tree.nodes.new("ShaderNodeValToRGB")
        noise.inputs["Scale"].default_value, noise.inputs["Detail"].default_value = 3.0, 8.0
        where = tree.nodes.new("ShaderNodeTexCoord")
        tree.links.new(where.outputs["Object"], noise.inputs["Vector"])
        for stop, shade in zip(ramp.color_ramp.elements, bone, strict=True):
            stop.color = (*shade, 1.0)
        tree.links.new(
            noise.outputs["Fac"] if "Fac" in noise.outputs else noise.outputs[0], ramp.inputs[0]
        )
        tree.links.new(ramp.outputs["Color"], skin.inputs["Base Color"])
    if relief:
        n, bump = tree.nodes.new("ShaderNodeTexImage"), tree.nodes.new("ShaderNodeNormalMap")
        n.image = relief[0].image
        n.image.colorspace_settings.name = "Non-Color"
        tree.links.new(n.outputs["Color"], bump.inputs["Color"])
        tree.links.new(bump.outputs["Normal"], skin.inputs["Normal"])
    return new, "picture" if colour else "corners" if mesh.color_attributes else "none"


def noted(folder, about):
    """Write down the pictures made so far in one move, so that a stopped run leaves a readable list."""
    (folder / "views.part").write_text(json.dumps(about))
    (folder / "views.part").replace(folder / "views.json")


def photographed(command, folder, patience, least=12, env=None):
    """Run the photographer. When time runs out, what it has made so far counts if there are enough pictures.

    Skulls that are alone in their species get the most pictures, so losing slow ones loses whole species.
    """
    try:
        done = subprocess.run(
            command, capture_output=True, text=True, timeout=patience, env=env
        )
        said = done.stdout + done.stderr
    except subprocess.TimeoutExpired:
        said = f"stopped after {patience} s"
    note = Path(folder) / "views.json"
    about = json.loads(note.read_text()) if note.exists() else dict(views=[])
    if len(about["views"]) < least:
        raise RuntimeError(f"{len(about['views'])} pictures, {said[-1500:]}")
    return about


def main(model, folder, views, seed, long=640, samples=32):
    import bpy
    from mathutils import Matrix

    rng, folder = np.random.default_rng(int(seed)), Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(model))
    scene = bpy.context.scene
    shapes = [o for o in scene.objects if o.type == "MESH" and len(o.data.polygons)]
    faces = sum(len(o.data.polygons) for o in shapes)
    points, places = [], [np.array(o.matrix_world) for o in shapes]
    for o, m in zip(shapes, places, strict=True):
        p = np.empty(len(o.data.vertices) * 3, np.float32)
        o.data.vertices.foreach_get("co", p)
        points.append(p.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3])
    points = np.concatenate(points)
    low, high = points.min(0), points.max(0)
    middle = (low + high) / 2
    reach = float(np.linalg.norm(points - middle, axis=1).max())
    fit = Matrix.Diagonal((1 / reach,) * 3 + (1.0,)) @ Matrix.Translation(-middle)
    low_bone, high_bone = (np.array(x) for x in BONE)
    bone = [tuple((c * rng.uniform(0.75, 1.05)).clip(0, 1)) for c in (low_bone, high_bone)]
    rough, kinds = rng.uniform(0.45, 0.9), set()
    for o, m in zip(shapes, places, strict=True):
        o.parent = None
        o.matrix_world = fit @ Matrix(m.tolist())
        if not o.data.materials:
            o.data.materials.append(None)
        for i, old in enumerate(list(o.data.materials)):
            o.data.materials[i], kind = painted(old, bone, rough, o.data)
            kinds.add(kind)
    points = (points - middle) / reach
    if len(points) > 60000:
        points = points[rng.permutation(len(points))[:60000]]
    world = scene.world = bpy.data.worlds.new("sky")
    world.use_nodes = True
    sky = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
    eye = bpy.data.objects.new("eye", bpy.data.cameras.new("eye"))
    lamp = bpy.data.objects.new("lamp", bpy.data.lights.new("lamp", "SUN"))
    for o in (eye, lamp):
        scene.collection.objects.link(o)
    scene.camera, r = eye, scene.render
    r.engine, r.film_transparent, r.use_persistent_data = "CYCLES", True, True
    r.threads_mode, r.threads = "FIXED", 1
    r.image_settings.file_format, r.image_settings.color_mode = "PNG", "RGBA"
    r.resolution_percentage = 100
    scene.cycles.samples, scene.cycles.max_bounces = int(samples), 3
    scene.cycles.use_denoising = True
    scene.view_settings.view_transform = "Standard"
    out = []
    about = dict(
        extent=(high - low).tolist(),
        faces=faces,
        shapes=len(shapes),
        colour=sorted(kinds),
        views=out,
    )
    # In mixed order, so that a run that is stopped early has still seen the skull from all sides.
    for n, towards in enumerate(rng.permutation(around(int(views), rng))):
        distance = math.exp(rng.uniform(math.log(2.5), math.log(9)))
        place, turned = camera(towards, distance, rng.uniform(0, 2 * math.pi))
        lens, shift, size = framed(points, place, turned, int(long))
        eye.matrix_world = Matrix.Translation(place) @ Matrix(turned.tolist()).to_4x4()
        eye.data.sensor_fit, eye.data.sensor_width, eye.data.lens = "AUTO", 36, lens
        eye.data.shift_x, eye.data.shift_y = shift
        eye.data.clip_start, eye.data.clip_end = 0.01, 100
        r.resolution_x, r.resolution_y = map(int, size)
        a = light(rng)
        beam = turned @ np.array(
            [
                math.sin(a["aside"]) * math.cos(a["turn"]),
                math.sin(a["aside"]) * math.sin(a["turn"]),
                math.cos(a["aside"]),
            ]
        )
        lamp.matrix_world = Matrix(camera(beam, 5, 0)[1].tolist()).to_4x4()
        lamp.data.energy, lamp.data.angle = a["lamp"], a["soft"]
        lamp.data.color = (
            (1.0, 1 - abs(a["warm"]) / 2, 1 - max(a["warm"], 0) * 2)
            if a["warm"] > 0
            else (1 + a["warm"], 1 + a["warm"] / 2, 1.0)
        )
        sky.inputs["Color"].default_value, sky.inputs["Strength"].default_value = (
            (1, 1, 1, 1),
            a["world"],
        )
        r.filepath = str(folder / f"{n:02d}.png")
        began = time.time()
        bpy.ops.render.render(write_still=True)
        out.append(
            dict(
                towards=towards.round(4).tolist(),
                up=turned[:, 1].round(4).tolist(),
                distance=round(distance, 2),
                seconds=round(time.time() - began, 1),
            )
        )
        noted(folder, about)


if __name__ == "__main__":
    main(*sys.argv[1:])

"""
PyMOL -> AR-Structural-Biology One-Step Exporter
------------------------------------------------
Usage inside PyMOL:
  1. Style your molecule however you want (hide labels/transparent surfaces if needed).
  2. Run:  run export_ar.py
  3. Call: export_ar carboxypeptidase
     (or:  export_ar carboxypeptidase, center_sel=resn GTY, scale_m=0.20)
"""

import os
import subprocess
import tempfile
from pymol import cmd

# ==============================================================================
# USER CONFIGURATION
# ==============================================================================
BLENDER_BIN = "/Applications/Blender.app/Contents/MacOS/Blender"
DEFAULT_OUTPUT_DIR = "."          # Folder where Android/ and IOS/ will be created
DEFAULT_CENTER_SEL = "all"        # Selection used to center the 3D model
DEFAULT_AR_SIZE_M = 0.20          # Target max dimension in meters (0.20 = 20 cm)
CLEAN_FOR_AR = True               # Hide 2D labels & surface transparency before export
# ==============================================================================

BLENDER_WORKER_CODE = """
import os
import sys
import bpy
import addon_utils

argv = sys.argv[sys.argv.index("--") + 1:]
wrl_path, out_dir, out_name, target_size = argv[0], argv[1], argv[2], float(argv[3])

android_dir = os.path.join(out_dir, "Android")
ios_dir = os.path.join(out_dir, "IOS")
os.makedirs(android_dir, exist_ok=True)
os.makedirs(ios_dir, exist_ok=True)

# 1. Clear startup objects without unloading extensions
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)

# 2. Enable X3D/VRML2 importer
import importlib
import inspect
for mod in addon_utils.modules():
    if "x3d" in mod.__name__.lower():
        addon_utils.enable(mod.__name__, default_set=False, persistent=False)
        # Bug in the importer (web3d_x3d_vrml2_format <= 2.5.2): per-vertex
        # colors (what PyMOL writes) are converted sRGB->linear TWICE, once
        # into "temp_custom_colors" and again when copied to "ColorPerCorner".
        # Result: much darker, over-saturated colors. Skip the first pass.
        try:
            imp = importlib.import_module(mod.__name__ + ".import_x3d")
            if "set_new_float_color_attribute(bpymesh, cco2)" in inspect.getsource(imp):
                _orig_set_col = imp.set_new_float_color_attribute
                def _set_col(bpymesh, color_data, name="ColorPerCorner", convert_to_linear=True):
                    if name == "temp_custom_colors":
                        convert_to_linear = False
                    return _orig_set_col(bpymesh, color_data, name, convert_to_linear)
                imp.set_new_float_color_attribute = _set_col
                print("[AR Export] Patched X3D importer double sRGB conversion")
        except Exception as e:
            print(f"[AR Export] Warning: could not patch X3D importer ({e})")

# 3. Import VRML2
bpy.ops.import_scene.x3d(filepath=wrl_path)

# 4. Convert PyMOL vertex colors into one plain material per color.
#    USDZ (iOS Quick Look) ignores vertex colors: Blender's USD exporter cannot
#    translate a "Color Attribute" node, so the material ends up grey (0.8).
#    Constant-color materials work everywhere (GLB and USDZ).
import numpy as np

MAX_MATERIALS = 128   # gradients (spectrum, b-factor) are quantized below this
meshes = [obj for obj in bpy.context.scene.objects if obj.type == 'MESH']
if not meshes:
    raise RuntimeError("No mesh objects found in exported VRML2 file.")

def face_colors(mesh):
    attr = mesh.color_attributes[0]
    n = len(attr.data)
    cols = np.empty(n * 4, dtype=np.float32)
    # color_srgb would be sRGB; .color is scene-linear, as Base Color expects
    attr.data.foreach_get("color", cols)
    cols = cols.reshape(n, 4)[:, :3]
    if attr.domain == 'POINT':
        vidx = np.empty(len(mesh.loops), dtype=np.int32)
        mesh.loops.foreach_get("vertex_index", vidx)
        cols = cols[vidx]
    starts = np.empty(len(mesh.polygons), dtype=np.int32)
    totals = np.empty(len(mesh.polygons), dtype=np.int32)
    mesh.polygons.foreach_get("loop_start", starts)
    mesh.polygons.foreach_get("loop_total", totals)
    # average the corners of each face
    return np.add.reduceat(cols, starts, axis=0) / totals[:, None]

def lin_to_srgb(c):
    c = np.clip(c, 0.0, 1.0)
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)

def srgb_to_lin(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

# Work in sRGB (PyMOL's own values) so quantization keeps exact PyMOL colors
colored = [(m, lin_to_srgb(face_colors(m.data)))
           for m in meshes if len(m.data.color_attributes)]

# Pick the finest quantization that stays under MAX_MATERIALS colors overall
all_cols = np.concatenate([c for _, c in colored]) if colored else np.zeros((0, 3))
for steps in (255, 64, 32, 16, 8):
    q = np.round(all_cols * steps).astype(np.int32)
    if len(np.unique(q, axis=0)) <= MAX_MATERIALS:
        break
print(f"[AR Export] {len(np.unique(q, axis=0)) if len(q) else 0} colors "
      f"(quantization 1/{steps})")

mat_cache = {}
def material_for(key):
    if key not in mat_cache:
        rgb = tuple(srgb_to_lin(k / steps) for k in key)   # Base Color is linear
        mat = bpy.data.materials.new(name=f"PyMOL_{len(mat_cache):03d}")
        mat.use_nodes = True
        # Find the node by type, not by name: node names are translated when
        # Blender's interface is in French ("BSDF guidé"...).
        nodes = mat.node_tree.nodes
        bsdf = next((n for n in nodes if n.type == 'BSDF_PRINCIPLED'), None)
        if bsdf is None:
            nodes.clear()
            out_node = nodes.new("ShaderNodeOutputMaterial")
            bsdf = nodes.new("ShaderNodeBsdfPrincipled")
            mat.node_tree.links.new(bsdf.outputs["BSDF"], out_node.inputs["Surface"])
        bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.45
        bsdf.inputs["Metallic"].default_value = 0.0
        mat.diffuse_color = (*rgb, 1.0)
        mat_cache[key] = mat
    return mat_cache[key]

for m, cols in colored:
    keys = [tuple(k) for k in np.round(cols * steps).astype(np.int32)]
    me = m.data
    me.materials.clear()
    slot = {}
    for key in dict.fromkeys(keys):
        slot[key] = len(me.materials)
        me.materials.append(material_for(key))
    me.polygons.foreach_set("material_index",
                            np.array([slot[k] for k in keys], dtype=np.int32))
    # Remove the color attributes: glTF viewers MULTIPLY COLOR_0 with the
    # material color, which would darken the result.
    for a in list(me.color_attributes):
        me.color_attributes.remove(a)
    me.update()

# Plain-colored shapes (PyMOL spheres/cylinders, "Material { diffuseColor }"):
# the importer copies the sRGB value as-is into Base Color, which is linear,
# so they come out washed out (1, 0.3, 0.3 red -> pink). Convert them once.
done = set(mat_cache.values())
for m in meshes:
    for mat in m.data.materials:
        if mat is None or mat in done:
            continue
        done.add(mat)
        rgb = tuple(srgb_to_lin(c) for c in mat.diffuse_color[:3])
        mat.diffuse_color = (*rgb, mat.diffuse_color[3])
        if mat.node_tree:
            for n in mat.node_tree.nodes:
                if n.type == 'BSDF_PRINCIPLED':
                    inp = n.inputs["Base Color"]
                    if not inp.is_linked:
                        inp.default_value = (*rgb, inp.default_value[3])

# 5. Join, center at origin, and scale to target AR size
bpy.ops.object.select_all(action='DESELECT')
for m in meshes:
    m.select_set(True)
bpy.context.view_layer.objects.active = meshes[0]
if len(meshes) > 1:
    bpy.ops.object.join()

obj = bpy.context.active_object
bpy.ops.object.origin_set(type='ORIGIN_GEOMETRY', center='BOUNDS')
obj.location = (0, 0, 0)

max_dim = max(obj.dimensions)
if max_dim > 0:
    s = target_size / max_dim
    obj.scale = (s, s, s)

# 6. Export GLB (Android) and USDZ (iOS)
glb_path = os.path.join(android_dir, f"{out_name}.glb")
usdz_path = os.path.join(ios_dir, f"{out_name}.usdz")

bpy.ops.export_scene.gltf(filepath=glb_path, export_format='GLB', export_materials='EXPORT')
bpy.ops.wm.usd_export(filepath=usdz_path, export_materials=True)
print(f"[AR Export] Saved {glb_path} and {usdz_path}")
"""


def export_ar(
    name="model_ar",
    out_dir=DEFAULT_OUTPUT_DIR,
    center_sel=DEFAULT_CENTER_SEL,
    scale_m=DEFAULT_AR_SIZE_M,
):
    """
    Export the current PyMOL scene directly to Android/<name>.glb and IOS/<name>.usdz.
    """
    out_dir = os.path.abspath(os.path.expanduser(out_dir))

    if not os.path.exists(BLENDER_BIN):
        print(f"[AR Export] Error: Blender not found at '{BLENDER_BIN}'. Check BLENDER_BIN.")
        return

    if CLEAN_FOR_AR:
        cmd.hide("labels")
        cmd.set("cartoon_transparency", 0.0)
        cmd.set("transparency", 0.0)

    cmd.center(center_sel)

    with tempfile.TemporaryDirectory() as tmpdir:
        wrl_path = os.path.join(tmpdir, f"{name}.wrl")
        worker_path = os.path.join(tmpdir, "blender_worker.py")

        print(f"[AR Export] Saving temporary VRML2 from PyMOL...")
        cmd.save(wrl_path)

        with open(worker_path, "w", encoding="utf-8") as f:
            f.write(BLENDER_WORKER_CODE)

        print(f"[AR Export] Converting to GLB & USDZ via Blender...")
        proc = subprocess.run(
            [
                BLENDER_BIN,
                "--background",
                "--python-exit-code", "1",   # report Python errors (default: 0)
                "--python",
                worker_path,
                "--",
                wrl_path,
                out_dir,
                name,
                str(scale_m),
            ],
            capture_output=True,
            text=True,
        )

        if proc.returncode != 0:
            print("[AR Export] Blender conversion failed:")
            print(proc.stderr or proc.stdout)
            return

        print(f"[AR Export] Success!")
        print(f"  -> Android : {os.path.join(out_dir, 'Android', name + '.glb')}")
        print(f"  -> iOS     : {os.path.join(out_dir, 'IOS', name + '.usdz')}")


cmd.extend("export_ar", export_ar)
print("Command 'export_ar' loaded. Example: export_ar carboxypeptidase")

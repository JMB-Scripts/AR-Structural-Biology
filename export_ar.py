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
for mod in addon_utils.modules():
    if "x3d" in mod.__name__.lower():
        addon_utils.enable(mod.__name__, default_set=False, persistent=False)

# 3. Import VRML2
bpy.ops.import_scene.x3d(filepath=wrl_path)

# 4. Bind vertex colors to Principled BSDF so GLB & USDZ preserve PyMOL colors
meshes = [obj for obj in bpy.context.scene.objects if obj.type == 'MESH']
if not meshes:
    raise RuntimeError("No mesh objects found in exported VRML2 file.")

for m in meshes:
    color_attrs = [a for a in m.data.color_attributes]
    if color_attrs:
        attr_name = color_attrs[0].name
        mat = bpy.data.materials.new(name=f"PyMOL_Mat_{m.name}")
        mat.use_nodes = True
        nodes = mat.node_tree.nodes
        links = mat.node_tree.links
        nodes.clear()

        out_node = nodes.new(type="ShaderNodeOutputMaterial")
        bsdf = nodes.new(type="ShaderNodeBsdfPrincipled")
        bsdf.inputs["Roughness"].default_value = 0.45

        vcol = nodes.new(type="ShaderNodeVertexColor")
        vcol.layer_name = attr_name

        links.new(vcol.outputs["Color"], bsdf.inputs["Base Color"])
        links.new(bsdf.outputs["BSDF"], out_node.inputs["Surface"])

        m.data.materials.clear()
        m.data.materials.append(mat)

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
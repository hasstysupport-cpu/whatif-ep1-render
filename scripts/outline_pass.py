"""outline_pass.py -- renders a flat silhouette matte for the outline composite.

blender -b scene.blend -P outline_pass.py -- --from 1 --to 60 --out DIR [--percent 100]

Every surface becomes pure white emission on black. One sample is enough, so this
pass is close to free next to the beauty render. compose.py turns the matte into a
line and lays it over the beauty frames.
"""
import bpy, sys, os, argparse

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
p = argparse.ArgumentParser()
p.add_argument("--from", dest="frm", type=int, default=1)
p.add_argument("--to", dest="to", type=int, default=1)
p.add_argument("--out", required=True)
p.add_argument("--percent", type=int, default=100)
p.add_argument("--samples", type=int, default=1)
p.add_argument("--still-frame", type=int, default=0)
p.add_argument("--only", default="", help="collection name: hide everything else")
a = p.parse_args(argv)

sc = bpy.context.scene
m = bpy.data.materials.new("MATTE")
m.use_nodes = True
nt = m.node_tree
for n in list(nt.nodes):
    if n.type != 'OUTPUT_MATERIAL':
        nt.nodes.remove(n)
out = [n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'][0]
em = nt.nodes.new("ShaderNodeEmission")
em.inputs[0].default_value = (1, 1, 1, 1)
em.inputs[1].default_value = 1.0
nt.links.new(em.outputs[0], out.inputs[0])

vl = bpy.context.view_layer
vl.material_override = m
sc.render.engine = 'CYCLES'
sc.cycles.device = 'CPU'
sc.cycles.samples = a.samples
sc.cycles.use_denoising = False
sc.cycles.max_bounces = 0
sc.cycles.diffuse_bounces = 0
sc.cycles.glossy_bounces = 0
sc.cycles.transmission_bounces = 0
sc.cycles.transparent_max_bounces = 0
sc.render.film_transparent = False
sc.view_settings.view_transform = 'Standard'
sc.render.image_settings.file_format = 'PNG'
sc.render.image_settings.color_mode = 'RGB'
sc.render.resolution_percentage = a.percent
sc.render.use_freestyle = False
w = bpy.data.worlds.new("BLACK")
sc.world = w
w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (0, 0, 0, 1)
w.node_tree.nodes["Background"].inputs[1].default_value = 0.0

if a.only:
    keep = bpy.data.collections.get(a.only)
    keepset = set(keep.objects) if keep else set()
    # Collection-level hiding is what Cycles honours here: per-object hide_render
    # was ignored on objects that are also linked into another collection, and the
    # whole set still rendered. Hide every other collection, then the objects.
    for _c in bpy.data.collections:
        if _c.name != a.only:
            _c.hide_render = True
    for ob in bpy.data.objects:
        if ob.type in ('MESH', 'CURVE') and ob not in keepset:
            ob.hide_render = True

os.makedirs(a.out, exist_ok=True)
frames = [a.still_frame] if a.still_frame else list(range(a.frm, a.to + 1))
for f in frames:
    sc.frame_set(f)
    sc.render.filepath = os.path.join(a.out, "m_%05d.png" % f)
    bpy.ops.render.render(write_still=True)
    print("MASK", f, flush=True)
print("DONE")

"""Convert the licensed G1 arm FBX pieces to local vertex buffers with Blender."""

import bpy, numpy as np, sys
from pathlib import Path

folder = Path(sys.argv[sys.argv.index("--") + 1]).resolve()
for fn in sorted((folder / "agig1").glob("*.fbx")):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=str(fn), use_anim=False)
    verts = []
    tris = []
    for ob in bpy.context.scene.objects:
        if ob.type != "MESH":
            continue
        d = ob.data
        d.calc_loop_triangles()
        tris.extend([[i + len(verts) for i in t.vertices] for t in d.loop_triangles])
        verts.extend([list(ob.matrix_world @ q.co) for q in d.vertices])
    assert verts, fn
    np.savez(fn.with_suffix(".npz"), v=np.array(verts), f=np.array(tris))
    print(fn.name, len(verts), np.ptp(np.array(verts), axis=0))

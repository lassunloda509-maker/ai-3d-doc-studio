"""
Headless Blender worker script.
Run via: blender -b -P blender_worker.py -- --scene-script scene_gen.py --character-gltf model.glb --out-dir ./frames
"""
import argparse
import math
import os
import sys
import bpy


def parse_args():
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1 :]
    else:
        argv = []
    parser = argparse.ArgumentParser()
    parser.add_argument("--scene-script", default="", help="Optional Gemini-generated bpy script")
    parser.add_argument("--character-gltf", default="", help="Optional Sketchfab .glb/.gltf character path")
    parser.add_argument("--out-dir", required=True)
    parser.add_argument("--duration", type=float, default=5.0)
    parser.add_argument("--fps", type=int, default=24)
    parser.add_argument("--width", type=int, default=854)
parser.add_argument("--height", type=int, default=480)
parser.add_argument("--samples", type=int, default=4)

    return parser.parse_args(argv)


def setup_lighting_and_camera(total_frames: int):
    bpy.ops.object.light_add(type="AREA", location=(4, -4, 5))
    key = bpy.context.active_object
    key.data.energy = 450
    key.data.color = (1.0, 0.95, 0.9)

    bpy.ops.object.light_add(type="AREA", location=(-5, 3, 2))
    fill = bpy.context.active_object
    fill.data.energy = 180
    fill.data.color = (0.4, 0.7, 1.0)

    bpy.ops.object.empty_add(type="PLAIN_AXES", location=(0, 0, 0.8))
    target = bpy.context.active_object
    target.name = "CamTarget"

    bpy.ops.object.camera_add(location=(5.5, -5.5, 2.5))
    cam = bpy.context.active_object
    bpy.context.scene.camera = cam
    track = cam.constraints.new(type="TRACK_TO")
    track.target = target
    track.track_axis = "TRACK_NEGATIVE_Z"
    track.up_axis = "UP_Y"

    for f in range(1, total_frames + 1, max(1, total_frames // 12)):
        angle = (f - 1) / max(1, total_frames - 1) * math.pi * 1.2
        cam.location = (math.cos(angle) * 5.0, math.sin(angle) * 5.0, 2.0 + 0.5 * math.sin(angle * 2))
        cam.keyframe_insert(data_path="location", frame=f)


def build_default_science_scene(total_frames: int):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene

    world = bpy.data.worlds.new("ScienceWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = (0.015, 0.025, 0.05, 1.0)
        bg.inputs[1].default_value = 1.0

    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=0.8, location=(0, 0, 0.8))
    core = bpy.context.active_object
    core.name = "AtomCore"
    mat_core = bpy.data.materials.new("CoreMat")
    mat_core.use_nodes = True
    bsdf = mat_core.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (0.1, 0.65, 1.0, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.85
    bsdf.inputs["Roughness"].default_value = 0.2
    core.data.materials.append(mat_core)

    for idx in range(3):
        bpy.ops.mesh.primitive_torus_add(
            major_radius=1.8 + idx * 0.45, minor_radius=0.03, location=(0, 0, 0.8)
        )
        ring = bpy.context.active_object
        ring.name = f"OrbitRing_{idx}"
        ring.rotation_euler = (math.radians(35 * idx), math.radians(45 * idx), 0)
        ring.keyframe_insert(data_path="rotation_euler", frame=1)
        ring.rotation_euler = (
            math.radians(35 * idx + 180),
            math.radians(45 * idx + 360),
            0,
        )
        ring.keyframe_insert(data_path="rotation_euler", frame=total_frames)

    setup_lighting_and_camera(total_frames)


def main():
    args = parse_args()
    os.makedirs(args.out_dir, exist_ok=True)
    total_frames = max(1, int(args.duration * args.fps))

        if args.scene_script and os.path.exists(args.scene_script):
        try:
            with open(args.scene_script, "r", encoding="utf-8") as f:
                exec(compile(f.read(), args.scene_script, "exec"), {"bpy": bpy, "math": math})
        except Exception as e:
            print("Scene script error, using default scene:", e)
            build_default_science_scene(total_frames)
    else:
        build_default_science_scene(total_frames)
        

    # Import optional Sketchfab character/model (.glb / .gltf)
    if args.character_gltf and os.path.exists(args.character_gltf):
        bpy.ops.import_scene.gltf(filepath=args.character_gltf)

    scene = bpy.context.scene
    if scene.camera is None:
        setup_lighting_and_camera(total_frames)

    scene.frame_start = 1
    scene.frame_end = total_frames
    scene.render.fps = args.fps
    scene.render.resolution_x = args.width
    scene.render.resolution_y = args.height
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = os.path.join(args.out_dir, "frame_")

    scene.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.get_devices()
    has_gpu = False
    for dev_type in ("OPTIX", "CUDA"):
        try:
            prefs.compute_device_type = dev_type
            for d in prefs.devices:
                if d.type != "CPU":
                    d.use = True
                    has_gpu = True
            if has_gpu:
                break
        except Exception:
            pass
    scene.cycles.device = "GPU" if has_gpu else "CPU"
    scene.cycles.samples = args.samples
    scene.cycles.use_denoising = True

    bpy.ops.render.render(animation=True)


if __name__ == "__main__":
    main()

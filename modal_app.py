import asyncio
import os
import subprocess
import uuid
import modal

app = modal.App("ai-3d-science-studio")

blender_image = (
    modal.Image.debian_slim(python_version="3.11")
    .apt_install(
        "wget", "xz-utils", "ffmpeg", "libxrender1", "libxi6",
        "libxkbcommon0", "libsm6", "libgl1", "libglu1-mesa", "libfontconfig1"
    )
    .run_commands(
        "wget -q https://download.blender.org/release/Blender4.2/blender-4.2.3-linux-x64.tar.xz -O /tmp/blender.tar.xz",
        "tar -xf /tmp/blender.tar.xz -C /opt && mv /opt/blender-4.2.3-linux-x64 /opt/blender && rm /tmp/blender.tar.xz",
        "ln -s /opt/blender/blender /usr/local/bin/blender"
    )
    .pip_install("google-genai>=1.0.0", "edge-tts>=6.1.12", "fastapi>=0.115.0", "pydantic>=2.7.0")
    .add_local_dir(".", remote_path="/root/studio")
)

vol = modal.Volume.from_name("ai-3d-studio-outputs", create_if_missing=True)


@app.function(
    image=blender_image,
    cpu=4.0, memory=4096,
    timeout=600,
    secrets=[modal.Secret.from_name("gemini-api-secret")],
    volumes={"/outputs": vol},
)
def render_documentary_job(prompt: str, duration_sec: float = 5.0, sketchfab_uid_or_url: str = "") -> str:
    import sys
    sys.path.insert(0, "/root/studio")
    from gemini_director import generate_documentary_plan
    from tts_subtitle_muxer import write_srt, generate_hindi_tts, mux_video
    from sketchfab_fetcher import download_sketchfab_model

    job_id = str(uuid.uuid4())[:8]
    work_dir = f"/outputs/{job_id}"
    frames_dir = f"{work_dir}/frames"
    os.makedirs(frames_dir, exist_ok=True)

    plan = generate_documentary_plan(prompt, duration_sec=duration_sec)
    scene_script = f"{work_dir}/scene_gen.py"
    with open(scene_script, "w", encoding="utf-8") as f:
        f.write(plan.blender_bpy_code)

    character_gltf = ""
    if sketchfab_uid_or_url.strip():
        character_gltf = download_sketchfab_model(sketchfab_uid_or_url, f"{work_dir}/assets")

    srt_path = f"{work_dir}/subtitles.srt"
    write_srt([s.model_dump() for s in plan.subtitles], srt_path)

    audio_path = f"{work_dir}/narration_hi.mp3"
    asyncio.run(generate_hindi_tts(plan.hindi_narration, audio_path))

    blender_cmd = [
        "blender", "-b", "-P", "/root/studio/blender_worker.py", "--",
        "--scene-script", scene_script,
        "--out-dir", frames_dir,
        "--duration", str(plan.duration_sec),
        "--fps", str(plan.fps),
    ]
    if character_gltf:
        blender_cmd.extend(["--character-gltf", character_gltf])

    subprocess.run(blender_cmd, check=True)

    out_mp4 = f"{work_dir}/final_documentary.mp4"
    mux_video(frames_dir, "frame_%04d.png", audio_path, srt_path, out_mp4, fps=plan.fps)
    vol.commit()
    return job_id


@app.function(image=blender_image, volumes={"/outputs": vol})
@modal.asgi_app()
def web_api():
    from fastapi import FastAPI, HTTPException
    from fastapi.middleware.cors import CORSMiddleware
    from fastapi.responses import FileResponse
    from pydantic import BaseModel

    api = FastAPI(title="AI 3D Documentary Studio")
    api.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

    class RenderRequest(BaseModel):
        prompt: str
        duration_sec: float = 5.0
        sketchfab_uid_or_url: str = ""

    @api.post("/generate")
    def start_render(req: RenderRequest):
        call = render_documentary_job.spawn(req.prompt, req.duration_sec, req.sketchfab_uid_or_url)
        return {"call_id": call.object_id, "status": "queued"}

    @api.get("/status/{call_id}")
    def check_status(call_id: str):
        call = modal.FunctionCall.from_id(call_id)
        try:
            job_id = call.get(timeout=0)
            return {"status": "completed", "job_id": job_id, "download_url": f"/download/{job_id}"}
        except TimeoutError:
            return {"status": "running"}
        except Exception as exc:
            return {"status": "failed", "error": str(exc)}

    @api.get("/download/{job_id}")
    def download_mp4(job_id: str):
        path = f"/outputs/{job_id}/final_documentary.mp4"
        if not os.path.exists(path):
            raise HTTPException(status_code=404, detail="Video not ready")
        return FileResponse(path, media_type="video/mp4", filename=f"science_doc_{job_id}.mp4")

    return api

# AI 3D Science Documentary Studio (Android-Controlled)

Control a cloud-based Blender 3D animation studio directly from your Android phone using Gemini API, Modal.com serverless GPUs, Edge TTS (Hindi voice-over), and FFmpeg (English subtitles + MP4 export).

## Project Structure

- `modal_app.py`: Serverless Modal.com GPU worker + FastAPI web API (`/generate`, `/status/{job_id}`, `/download/{job_id}`).
- `gemini_director.py`: Calls Gemini API (`google-genai`) to turn a short prompt into a structured Hindi narration script, English `.srt` subtitles, and a Blender `bpy` Python scene script.
- `blender_worker.py`: Headless Blender `bpy` script (procedural 3D science objects, 3-point lighting, orbiting camera keyframes, Cycles/EEVEE rendering).
- `tts_subtitle_muxer.py`: Generates Hindi audio via `edge-tts` (`hi-IN-MadhurNeural`) and muxes PNG frames + audio + burned-in English subtitles into an H.264 MP4 via FFmpeg.
- `android_ui/index.html`: Mobile-first web controller for Android Chrome.
- `test_local_5s.py`: Local/CI 5-second WebGL2 + FFmpeg verification test (no GPU or API keys required).
- `.github/workflows/deploy.yml`: Optional GitHub Actions workflow to deploy to Modal automatically.

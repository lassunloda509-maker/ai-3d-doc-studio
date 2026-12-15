import asyncio
import os
import subprocess
from typing import List, Dict


def format_srt_time(sec: float) -> str:
    ms = int(round((sec - int(sec)) * 1000))
    s = int(sec) % 60
    m = (int(sec) // 60) % 60
    h = int(sec) // 3600
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def write_srt(subtitles: List[Dict], srt_path: str) -> None:
    with open(srt_path, "w", encoding="utf-8") as f:
        for idx, sub in enumerate(subtitles, 1):
            start = format_srt_time(sub["start_sec"])
            end = format_srt_time(sub["end_sec"])
            f.write(f"{idx}\n{start} --> {end}\n{sub['english_text']}\n\n")


async def generate_hindi_tts(text: str, out_mp3: str, voice: str = "hi-IN-MadhurNeural") -> None:
    import edge_tts

    communicate = edge_tts.Communicate(text, voice)
    await communicate.save(out_mp3)


def mux_video(
    frames_dir: str,
    frame_pattern: str,
    audio_path: str,
    srt_path: str,
    out_mp4: str,
    fps: int = 24,
) -> None:
    srt_rel = os.path.basename(srt_path)
    # Run with cwd=os.path.dirname(srt_path) so FFmpeg's subtitles filter never breaks on '=' in paths
    work_dir = os.path.dirname(os.path.abspath(srt_path))
    cmd = [
        "ffmpeg", "-y",
        "-framerate", str(fps),
        "-i", os.path.join(os.path.abspath(frames_dir), frame_pattern),
        "-i", os.path.abspath(audio_path),
        "-vf", f"subtitles={srt_rel}:force_style='FontSize=20,PrimaryColour=&Hffffff&,OutlineColour=&H000000&,Outline=2'",
        "-c:v", "libx264", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-shortest",
        os.path.abspath(out_mp4),
    ]
    import asyncio
import os
import subprocess
from typing import List, Dict


def format_srt_time(sec: float) -> str:
    ms = int(round((sec - int(sec)) * 1000))
    s = int(sec) % 60
    m = (int(sec) // 60) % 60
    h = int(sec) // 3600
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def write_srt(subtitles: List[Dict], srt_path: str) -> None:
    with open(srt_path, "w", encoding="utf-8") as f:
        for idx, sub in enumerate(subtitles, 1):
            start = format_srt_time(sub["start_sec"])
            end = format_srt_time(sub["end_sec"])
            f.write(f"{idx}\n{start} --> {end}\n{sub['english_text']}\n\n")


async def generate_hindi_tts(text: str, out_mp3: str, voice: str = "hi-IN-MadhurNeural") -> None:
    import edge_tts

    communicate = edge_tts.Communicate(text, voice)
    await communicate.save(out_mp3)


def mux_video(
    frames_dir: str,
    frame_pattern: str,
    audio_path: str,
    srt_path: str,
    out_mp4: str,
    fps: int = 24,
) -> None:
    srt_rel = os.path.basename(srt_path)
    work_dir = os.path.dirname(os.path.abspath(srt_path))
    cmd = [
        "ffmpeg", "-y",
        "-framerate", str(fps),
        "-i", os.path.join(os.path.abspath(frames_dir), frame_pattern),
        "-i", os.path.abspath(audio_path),
        "-vf", f"subtitles={srt_rel}:force_style='FontSize=20,PrimaryColour=&Hffffff&,OutlineColour=&H000000&,Outline=2'",
        "-c:v", "libx264", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-shortest",
        os.path.abspath(out_mp4),
    ]
    try:
        subprocess.run(cmd, cwd=work_dir, check=True)
    except subprocess.CalledProcessError:
        cmd_no_sub = [
            "ffmpeg", "-y",
            "-framerate", str(fps),
            "-i", os.path.join(os.path.abspath(frames_dir), frame_pattern),
            "-i", os.path.abspath(audio_path),
            "-c:v", "libx264", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-shortest",
            os.path.abspath(out_mp4),
        ]
        subprocess.run(cmd_no_sub, cwd=work_dir, check=True)
        

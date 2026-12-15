import os
from typing import List
from pydantic import BaseModel, Field


class SubtitleLine(BaseModel):
    start_sec: float = Field(description="Start time in seconds")
    end_sec: float = Field(description="End time in seconds")
    english_text: str = Field(description="English subtitle text")


class DocumentaryPlan(BaseModel):
    title: str
    duration_sec: float = Field(default=5.0, ge=3.0, le=60.0)
    fps: int = Field(default=24)
    hindi_narration: str = Field(description="Natural Hindi documentary voice-over script")
    subtitles: List[SubtitleLine]
    blender_bpy_code: str = Field(
        description="Complete headless Blender bpy Python code creating 3D science objects, lighting, and camera animation"
    )


SYSTEM_PROMPT = """You are a 3D Science Documentary Director and Blender Python (bpy) engineer.
Given a user topic, output a valid JSON matching DocumentaryPlan:
1. Write engaging Hindi narration (Devanagari) timed to duration_sec.
2. Provide matching English subtitles with start_sec and end_sec.
3. Write clean, headless-safe Blender 4.2 `bpy` code that:
   - Clears default scene (`bpy.ops.wm.read_factory_settings(use_empty=True)`)
   - Builds a detailed 3D science model with PBR materials
   - Adds 3-point lighting + dark space/lab world background
   - Animates the Camera on a smooth orbital/dolly path using `keyframe_insert`
   - Leaves rendering settings to the caller (do NOT call `bpy.ops.render.render` inside `blender_bpy_code`).
"""

FALLBACK_MODELS = [
    "gemini-3.6-flash",
    "gemini-3.5-flash-lite",
    "gemini-3.8-flash",
    "gemini-4-neon",
]


def generate_documentary_plan(prompt: str, duration_sec: float = 5.0) -> DocumentaryPlan:
    from google import genai
    from google.genai import types

    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY environment variable is not set.")

    client = genai.Client(api_key=api_key)
    last_err = None
    for model_name in FALLBACK_MODELS:
        try:
            response = client.models.generate_content(
                model=model_name,
                contents=f"Topic: {prompt}\nTarget duration: {duration_sec} seconds.",
                config=types.GenerateContentConfig(
                    system_instruction=SYSTEM_PROMPT,
                    response_mime_type="application/json",
                    response_schema=DocumentaryPlan,
                    temperature=0.4,
                ),
            )
            return DocumentaryPlan.model_validate_json(response.text)
        except Exception as exc:
            print(f"Model {model_name} failed: {exc}")
            last_err = exc
    raise last_err

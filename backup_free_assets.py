"""
Batch asset backup utility for Android/Termux/Codespaces/Cloud.
Downloads your Sketchfab models (using SKETCHFAB_API_TOKEN) and direct .glb/.gltf URLs
into ./backup_assets/ for offline reuse in Blender.
"""
import os
import urllib.request
from sketchfab_fetcher import download_sketchfab_model

BACKUP_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "backup_assets")

SKETCHFAB_MODELS = [
    "https://skfb.ly/oKuTP",
    # Add more Sketchfab URLs or UIDs here
]

DIRECT_GLB_URLS = {
    # Example: "duck_sample.glb": "https://raw.githubusercontent.com/KhronosGroup/glTF-Sample-Assets/main/Models/Duck/glTF-Binary/Duck.glb"
}


def main():
    os.makedirs(BACKUP_DIR, exist_ok=True)
    token = os.environ.get("SKETCHFAB_API_TOKEN", "")

    for url in SKETCHFAB_MODELS:
        if not token:
            print(f"[SKIP] Set SKETCHFAB_API_TOKEN to download {url}")
            continue
        try:
            path = download_sketchfab_model(url, os.path.join(BACKUP_DIR, "sketchfab"), api_token=token)
            print(f"[OK] Saved Sketchfab model: {path}")
        except Exception as exc:
            print(f"[ERR] Failed {url}: {exc}")

    for name, direct_url in DIRECT_GLB_URLS.items():
        dest = os.path.join(BACKUP_DIR, name)
        try:
            urllib.request.urlretrieve(direct_url, dest)
            print(f"[OK] Saved direct GLB: {dest}")
        except Exception as exc:
            print(f"[ERR] Failed {name}: {exc}")


if __name__ == "__main__":
    main()

import json
import os
import re
import urllib.request
import zipfile


def extract_sketchfab_uid(uid_or_url: str) -> str:
    uid_or_url = uid_or_url.strip()
    if "skfb.ly/" in uid_or_url:
        req = urllib.request.Request(uid_or_url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=15) as resp:
            uid_or_url = resp.geturl()

    match = re.search(r"([0-9a-fA-F]{32})", uid_or_url)
    if match:
        return match.group(1)
    if re.fullmatch(r"[0-9a-fA-F]{20,40}", uid_or_url):
        return uid_or_url
    raise ValueError(f"Could not extract Sketchfab model UID from: {uid_or_url}")


def download_sketchfab_model(uid_or_url: str, dest_dir: str, api_token: str = "") -> str:
    """
    Downloads a downloadable Sketchfab model (glb/gltf) using Sketchfab Data API v3
    and returns the path to the local .glb or .gltf file for Blender import.
    """
    token = api_token or os.environ.get("SKETCHFAB_API_TOKEN", "")
    if not token:
        raise RuntimeError("SKETCHFAB_API_TOKEN is required to download models via Sketchfab API.")

    uid = extract_sketchfab_uid(uid_or_url)
    os.makedirs(dest_dir, exist_ok=True)

    req = urllib.request.Request(
        f"https://api.sketchfab.com/v3/models/{uid}/download",
        headers={"Authorization": f"Token {token}"},
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.loads(resp.read().decode("utf-8"))

    if "glb" in data and data["glb"].get("url"):
        out_glb = os.path.join(dest_dir, f"{uid}.glb")
        urllib.request.urlretrieve(data["glb"]["url"], out_glb)
        return out_glb

    if "gltf" in data and data["gltf"].get("url"):
        zip_path = os.path.join(dest_dir, f"{uid}_gltf.zip")
        extract_dir = os.path.join(dest_dir, uid)
        urllib.request.urlretrieve(data["gltf"]["url"], zip_path)
        with zipfile.ZipFile(zip_path, "r") as zf:
            zf.extractall(extract_dir)
        for root, _, files in os.walk(extract_dir):
            for fn in files:
                if fn.lower().endswith((".glb", ".gltf")):
                    return os.path.join(root, fn)

    raise RuntimeError(f"No glb/gltf download format available for Sketchfab UID {uid}.")

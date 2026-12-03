#!/usr/bin/env python3
"""Download the free CC0 assets this project uses into assets_dl/ (works on Windows, macOS, Linux; stdlib only).
   python scripts/fetch_assets.py"""
import os, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
QUATERNIUS = {  # Ultimate Animated Character Pack (CC0) - public Google Drive files linked from quaternius.com
    "Casual2_Female.gltf": "1ou-CadwWpR_ita6L96e169IrVUFCqWBN",
    "Casual2_Male.gltf": "1L2h3GVVJxa-_8sHnqOL-g4n7fQlD-Fdm",
    "Casual3_Female.gltf": "1fjKYtYFGqBsfgCwRxRc3Zp4blfxXFSRu",
    "Casual3_Male.gltf": "1lu0NtOCZ8KAM3R9HU1spzWzqdK-_Fn-H",
    "Casual_Female.gltf": "1E79ks2jbMt5iIrI8Ag9lRgA0VRnfU4pk",
    "Casual_Male.gltf": "1rrj82IYNaSWj5ySxR6fW9oojyHFiW7_r",
}
HDRIS = ["kloppenheim_06_puresky", "belfast_sunset_puresky", "citrus_orchard_road_puresky"]  # Poly Haven, CC0


def get(url, dst):
    if os.path.exists(dst) and os.path.getsize(dst) > 0:
        print("have", os.path.basename(dst)); return
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    req = urllib.request.Request(url, headers={"User-Agent": "asset-fetch/1.0"})
    with urllib.request.urlopen(req, timeout=300) as r, open(dst + ".part", "wb") as f:
        f.write(r.read())
    os.replace(dst + ".part", dst)
    print("got ", os.path.basename(dst))


for name, fid in QUATERNIUS.items():
    get(f"https://drive.usercontent.google.com/download?id={fid}&export=download&confirm=t",
        os.path.join(ROOT, "assets_dl", "quaternius_uacp", "glTF", name))
for h in HDRIS:
    get(f"https://dl.polyhaven.org/file/ph-assets/HDRIs/hdr/2k/{h}_2k.hdr", os.path.join(ROOT, "assets_dl", "polyhaven", h + ".hdr"))

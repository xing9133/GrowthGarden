#!/usr/bin/env python3
"""Generate pre-recorded, expressive Mandarin MP3s from public training prompts.

Run on a trusted computer, never in the public browser. Requires an Azure Speech
resource; set AZURE_SPEECH_KEY and AZURE_SPEECH_REGION in the environment.
Only static prompts in the checked-in file are transmitted, not child data.
"""
import argparse
import hashlib
import json
import os
import re
import urllib.request
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parents[1]
PROMPTS = ROOT / "assets/audio/child-voice-prompts.json"
OUT = ROOT / "assets/audio/child-voice"
VOICE = "zh-CN-XiaoxiaoNeural"
STYLES = {"friendly", "cheerful", "gentle"}
FORMAT = "growthgarden-child-voice-v1"

def atomic_write(path, data):
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_bytes(data)
    tmp.replace(path)

def ssml(text, style):
    if style not in STYLES or not isinstance(text, str) or not 0 < len(text) <= 500:
        raise ValueError("Invalid prompt or style")
    rate = "-5%" if style == "cheerful" else "-12%"
    return ('<speak version="1.0" xmlns="http://www.w3.org/2001/10/synthesis" '
            'xmlns:mstts="https://www.w3.org/2001/mstts" xml:lang="zh-CN">'
            f'<voice name="{VOICE}"><mstts:express-as style="{style}">'
            f'<prosody rate="{rate}">{escape(text)}</prosody></mstts:express-as></voice></speak>')

def synthesize(text, style, key, region):
    endpoint = f"https://{region}.tts.speech.microsoft.com/cognitiveservices/v1"
    request = urllib.request.Request(endpoint, data=ssml(text, style).encode("utf-8"),
        headers={"Ocp-Apim-Subscription-Key": key, "Content-Type": "application/ssml+xml",
                 "X-Microsoft-OutputFormat": "audio-24khz-48kbitrate-mono-mp3",
                 "User-Agent": "GrowthGarden-voice-pack"}, method="POST")
    with urllib.request.urlopen(request, timeout=45) as response:
        data = response.read(2_000_001)
    if not 128 <= len(data) <= 2_000_000 or not (data.startswith(b"ID3") or data[0] == 255 and data[1] & 224 == 224):
        raise ValueError("Unexpected MP3 response")
    return data

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--limit", type=int, default=20, help="Maximum new clips in this run (1-300)")
    parser.add_argument("--dry-run", action="store_true", help="Inspect fixed prompt count; no network")
    args = parser.parse_args()
    if not 1 <= args.limit <= 300:
        parser.error("--limit must be 1-300")
    obj = json.loads(PROMPTS.read_text(encoding="utf-8"))
    if obj["format"] != "growthgarden-child-voice-prompts-v1":
        raise ValueError("Invalid prompt catalog")
    prompts = obj["prompts"]
    if len({x["text"] for x in prompts}) != len(prompts):
        raise ValueError("Duplicate prompts")
    for p in prompts:
        ssml(p["text"], p["style"])
    if args.dry_run:
        print(f"{len(prompts)} fixed public prompts; up to {args.limit} new clips per run.")
        return
    key, region = os.environ.get("AZURE_SPEECH_KEY"), os.environ.get("AZURE_SPEECH_REGION", "")
    if not key or not re.fullmatch(r"[a-z0-9]{3,30}", region):
        raise SystemExit("Configure AZURE_SPEECH_KEY and AZURE_SPEECH_REGION securely.")
    OUT.mkdir(parents=True, exist_ok=True)
    manifest_path = OUT / "manifest.json"
    old = json.loads(manifest_path.read_text(encoding="utf-8")) if manifest_path.exists() else {}
    old_clips = old.get("clips", {}) if old.get("format") == FORMAT and old.get("voice") == VOICE else {}
    clips = {}
    for p in prompts:
        text, style = p["text"], p["style"]
        filename = hashlib.sha256((VOICE+"\n"+style+"\n"+text).encode()).hexdigest()+".mp3"
        if old_clips.get(text) == filename and (OUT / filename).is_file():
            clips[text] = filename
    generated = 0
    for p in prompts:
        text, style = p["text"], p["style"]
        if text in clips:
            continue
        if generated >= args.limit:
            break
        filename = hashlib.sha256((VOICE+"\n"+style+"\n"+text).encode()).hexdigest()+".mp3"
        data = synthesize(text, style, key, region)
        atomic_write(OUT / filename, data)
        clips[text] = filename
        generated += 1
        atomic_write(manifest_path, (json.dumps({"format": FORMAT, "voice": VOICE, "clips": clips}, ensure_ascii=False, indent=2)+"\n").encode("utf-8"))
        print(f"Generated clip {generated}; total {len(clips)}")
    print(f"Ready: {len(clips)} / {len(prompts)} clips. Listen before publishing.")
if __name__ == "__main__":
    main()

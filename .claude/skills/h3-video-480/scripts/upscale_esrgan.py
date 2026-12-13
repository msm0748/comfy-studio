"""Upscale finished 480p videos to 720p with Real-ESRGAN x2 (-> 2x) then Lanczos to 1280x720 (720x1280 portrait).
Audio is copied from the source. Output: next to the source in ComfyUI output, named <stem>_esrgan720.

Usage (ComfyUI's embedded Python, -I):
  python.exe -I upscale_esrgan.py <video.mp4> [<video2.mp4> ...]
"""
import json, os, re, shutil, subprocess, sys, time, urllib.error, urllib.request

API = "http://127.0.0.1:8188"
COMFY = r"C:\ComfyUI\ComfyUI_windows_portable\ComfyUI"
MODEL = "RealESRGAN_x2plus.pth"
OUTPUT = os.path.join(COMFY, "output")

def size(path):
    w, h = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "stream=width,height", "-of", "csv=p=0", path],
                          capture_output=True, text=True, check=True).stdout.strip().split(",")[:2]
    return int(w), int(h)

def run(g):
    req = urllib.request.Request(API + "/prompt", json.dumps({"prompt": g}).encode(), {"Content-Type": "application/json"})
    try: pid = json.load(urllib.request.urlopen(req))["prompt_id"]
    except urllib.error.HTTPError as e: sys.exit("submit failed: " + e.read().decode()[:3000])
    t0 = time.time()
    while True:
        h = json.load(urllib.request.urlopen(f"{API}/history/{pid}"))
        if pid in h:
            st = h[pid]["status"]
            if st.get("status_str") != "success": sys.exit("job failed: " + json.dumps(st)[:3000])
            f = (h[pid]["outputs"]["save"].get("videos") or h[pid]["outputs"]["save"]["images"])[0]
            return os.path.join(OUTPUT, f["subfolder"], f["filename"]), round(time.time() - t0, 1)
        time.sleep(1)

n = lambda c, i: {"class_type": c, "inputs": i}
for src in sys.argv[1:]:
    src = os.path.abspath(src)
    w, h = size(src)
    tw, th = (720, 1280) if h > w else (1280, 720)
    # Output goes to the source's folder under ComfyUI output, or esrgan/ if the source is elsewhere.
    rel = os.path.relpath(os.path.dirname(src), OUTPUT)
    sub = "esrgan" if rel.startswith("..") or os.path.isabs(rel) else rel.replace("\\", "/")
    stem = re.sub(r"_\d{5}_$", "", os.path.splitext(os.path.basename(src))[0])  # drop ComfyUI's _00001_ counter
    os.makedirs(os.path.join(COMFY, "input", "esrgan_src"), exist_ok=True)
    shutil.copy(src, os.path.join(COMFY, "input", "esrgan_src", stem + ".mp4"))
    g = {
        "load": n("LoadVideo", {"file": f"esrgan_src/{stem}.mp4"}),
        "parts": n("GetVideoComponents", {"video": ["load", 0]}),
        "model": n("UpscaleModelLoader", {"model_name": MODEL}),
        "up": n("ImageUpscaleWithModel", {"upscale_model": ["model", 0], "image": ["parts", 0]}),
        "fit": n("ImageScale", {"image": ["up", 0], "upscale_method": "lanczos", "width": tw, "height": th, "crop": "center"}),
        "video": n("CreateVideo", {"images": ["fit", 0], "audio": ["parts", 1], "fps": ["parts", 2]}),
        "save": n("SaveVideo", {"video": ["video", 0], "filename_prefix": f"{sub}/{stem}_esrgan720", "format": "mp4", "format.codec": "h264", "format.codec.encoding": "auto"}),
    }
    print(f"{stem}: {w}x{h} -> {tw}x{th} start {time.strftime('%H:%M:%S')}", flush=True)
    out, sec = run(g)
    print(f"  done {sec}s -> {out}", flush=True)

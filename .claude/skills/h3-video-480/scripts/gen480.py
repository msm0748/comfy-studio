"""MiniMax H3 Singularity V2, 864x480 single-stage video generation (no upscale).

Usage (run with ComfyUI's embedded Python, -I):
  python.exe -I gen480.py <spec.json>

spec.json:
{
  "name": "my_job",                 # output/<name>/ and input/<name>/
  "mode": "ref",                    # "ref" (character reference image, new scenes), "i2v" (image is the first frame), "t2v" (text only)
  "image": "C:/path/to/image.png",  # required for ref / i2v
  "aspect": "landscape",            # "landscape" 864x480 or "portrait" 480x864
  "seconds": 5,                     # 5-10
  "clips": ["prompt 1", "prompt 2"] # in ref mode refer to the person as <Picture 1>
}
Resumable: finished clips are recorded in output/<name>/state.json and skipped on rerun.
"""
import json, math, os, random, shutil, sys, time, urllib.error, urllib.request

API = "http://127.0.0.1:8188"
COMFY = r"C:\ComfyUI\ComfyUI_windows_portable\ComfyUI"
UNET = "Minimax-h3_Singularity_ref2va_v2_pruned_int8.safetensors"
LORA = "minimax_h3_ref2v_lightx2v_turbo_4step_v0.1_resized_avg_rank_20_bf16.safetensors"
# Studio's two-pass schedule (beta, shift 12) run in one pass at 480p: 9 steps.
SIGMAS = "1.000000, 0.994988, 0.982512, 0.960745, 0.923360, 0.855292, 0.720733, 0.424908, 0.212454, 0.000000"

spec = json.load(open(sys.argv[1], encoding="utf-8"))
name, mode = spec["name"], spec.get("mode", "ref")
if mode not in ("ref", "i2v", "t2v"): sys.exit("mode must be ref, i2v or t2v")
W, H = (480, 864) if spec.get("aspect") == "portrait" else (864, 480)
seconds = int(spec.get("seconds", 5))
if not 5 <= seconds <= 10: sys.exit("seconds must be 5-10")
FRAMES = math.ceil((seconds * 24 - 5) / 17) * 17 + 5
out_dir = os.path.join(COMFY, "output", name); os.makedirs(out_dir, exist_ok=True)
state_path = os.path.join(out_dir, "state.json")
state = json.load(open(state_path, encoding="utf-8")) if os.path.exists(state_path) else {}
def save(): json.dump(state, open(state_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

image_name = None
if mode != "t2v":
    src = spec.get("image") or sys.exit("image is required for ref / i2v")
    os.makedirs(os.path.join(COMFY, "input", name), exist_ok=True)
    shutil.copy(src, os.path.join(COMFY, "input", name, "source" + os.path.splitext(src)[1]))
    image_name = f"{name}/source{os.path.splitext(src)[1]}"

n = lambda c, i: {"class_type": c, "inputs": i}
def graph(prompt, seed, idx):
    g = {
        "unet": n("UNETLoader", {"unet_name": UNET, "weight_dtype": "default"}),
        "attention": n("ModelAttentionBackend", {"model": ["unet", 0], "attention": "comfy kitchen attention"}),
        "shift": n("MiniMaxH3SigmaShift", {"model": ["attention", 0], "shift_video": 12, "shift_audio": 3}),
        "lora": n("LoraLoaderModelOnly", {"model": ["shift", 0], "lora_name": LORA, "strength_model": 1}),
        "clip": n("CLIPLoader", {"clip_name": "qwen3vl_32b_minimax_h3_nvfp4_awq.safetensors", "type": "minimax", "device": "default"}),
        "video_vae": n("VAELoader", {"vae_name": "minimax_h3_video_vae_fp16.safetensors"}),
        "audio_vae": n("VAELoader", {"vae_name": "minimax_h3_audio_vae_fp32.safetensors"}),
        "noise": n("RandomNoise", {"noise_seed": seed}),
        "sampler": n("KSamplerSelect", {"sampler_name": "euler"}),
        "sigmas": n("ManualSigmas", {"sigmas": SIGMAS}),
    }
    if image_name: g["image"] = n("LoadImage", {"image": image_name})
    if mode == "i2v":
        # first_frame is stretched to fit, so center-crop to the output aspect first
        g["frame"] = n("ImageScale", {"image": ["image", 0], "upscale_method": "lanczos", "width": W, "height": H, "crop": "center"})
        g["cond"] = n("MiniMaxH3ImageToVideo", {"clip": ["clip", 0], "vae": ["video_vae", 0], "prompt": prompt, "width": W, "height": H, "length": FRAMES, "first_frame": ["frame", 0]})
    else:
        inputs = {"clip": ["clip", 0], "vae": ["video_vae", 0], "audio_vae": ["audio_vae", 0], "prompt": prompt, "width": W, "height": H, "length": FRAMES, "ref_image_size": "match"}
        if mode == "ref": inputs["ref_images.ref_image_0"] = ["image", 0]
        g["cond"] = n("MiniMaxH3ReferenceToVideo", inputs)
    g["guider"] = n("BasicGuider", {"model": ["lora", 0], "conditioning": ["cond", 0]})
    g["sample"] = n("SamplerCustomAdvanced", {"noise": ["noise", 0], "guider": ["guider", 0], "sampler": ["sampler", 0], "sigmas": ["sigmas", 0], "latent_image": ["cond", 1]})
    g["decode"] = n("VAEDecode", {"samples": ["sample", 0], "vae": ["video_vae", 0]})
    g["audio"] = n("VAEDecodeAudio", {"samples": ["sample", 0], "vae": ["audio_vae", 0]})
    g["video"] = n("CreateVideo", {"images": ["decode", 0], "audio": ["audio", 0], "fps": 24})
    g["save"] = n("SaveVideo", {"video": ["video", 0], "filename_prefix": f"{name}/clip{idx}_480p", "format": "mp4", "format.codec": "h264", "format.codec.encoding": "auto"})
    return g

def run(g):
    req = urllib.request.Request(API + "/prompt", json.dumps({"prompt": g}).encode(), {"Content-Type": "application/json"})
    try: pid = json.load(urllib.request.urlopen(req))["prompt_id"]
    except urllib.error.HTTPError as e: sys.exit("submit failed: " + e.read().decode()[:3000])
    t0 = time.time()
    while True:
        h = json.load(urllib.request.urlopen(f"{API}/history/{pid}"))
        if pid in h:
            st = h[pid]["status"]
            # After an aimdo "VRAM Allocation failed" error, restart ComfyUI instead of retrying in the same process.
            if st.get("status_str") != "success": sys.exit("job failed (restart ComfyUI before retrying): " + json.dumps(st)[:3000])
            f = (h[pid]["outputs"]["save"].get("videos") or h[pid]["outputs"]["save"]["images"])[0]
            return os.path.join(COMFY, "output", f["subfolder"], f["filename"]), round(time.time() - t0, 1)
        time.sleep(2)

for i, prompt in enumerate(spec["clips"], 1):
    key = f"clip{i}"
    if key in state: continue
    seed = random.randint(0, 2**48 - 1)
    print(f"clip {i}/{len(spec['clips'])} start {time.strftime('%H:%M:%S')}", flush=True)
    out, sec = run(graph(prompt, seed, i))
    state[key] = {"file": out, "seconds": sec, "seed": seed}; save()
    print(f"  done {sec}s -> {out}", flush=True)
print("ALL DONE", time.strftime("%H:%M:%S"))

"""the driver vs Selin — H3 Ref2VA (realistic-skin stack) driven by the Blender fight through the Fun ControlNet union patch.

Graph: Singularity ref2va int8 -> LoRA EMA-600 -> LoRA People -> MiniMaxH3FunControlNetApply(control = depth of the
Workbench fight render [+ DWPose]) -> DualClock T8 sampler; conditioning = MiniMaxH3ReferenceToVideo with pictures
(the driver face front/3-4 from Nano Banana, Selin master + full body, the empty location plate) and the prompt file.

Env: FH_TAG, FH_PROMPT (file), FH_CTRL_VIDEO (input root mp4), FH_CTRL (depth|pose|both), FH_STRENGTH, FH_END,
     FH_W, FH_H, FH_LEN, FH_STEPS, FH_SEED, FH_REFS (comma list, ComfyUI input relative), FH_REF_SIZE (match|max)"""
import json, os, sys, time, urllib.request, uuid

HERE = os.path.dirname(os.path.abspath(__file__))
E = os.environ.get
HOST = "127.0.0.1:8188"
UNET = "h3\\Minimax-h3_Singularity_ref2va_Pruned_v1.3_int8.safetensors"
EMA = "h3\\minimax_h3_turbo_v4_step600_ema_pruned_comfyui.safetensors"
PEOPLE = "h3\\minimax-h3-people.safetensors"
CLIP = "h3\\qwen3vl_32b_minimax_h3_nvfp4_awq.safetensors"
VVAE = "h3\\minimax_h3_video_vae_fp16.safetensors"
AVAE = "h3\\minimax_h3_audio_vae_fp32.safetensors"
PATCH = "minimax_h3_fun_controlnet_union_pruned_int8_convrot.safetensors"
REFS = ("character/character_ref_1_face_front.jpg,character/character_ref_2_face_34.jpg,fight/selin_master.png,fight/selin_full.png,"
        "fight/loc_fight_gold.png")


def api(path, data=None):
    req = urllib.request.Request(f"http://{HOST}{path}", data=json.dumps(data).encode() if data is not None else None,
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        body = r.read()
        return json.loads(body) if body else {}


def build():
    tag = E("FH_TAG", "fight_t1")
    W, H, L = int(E("FH_W", "576")), int(E("FH_H", "1024")), int(E("FH_LEN", "141"))
    prompt = open(E("FH_PROMPT", os.path.join(HERE, "prompt_fight_v1.txt")), encoding="utf-8").read().strip()
    g = {}

    def N(k, t, **inputs):
        g[k] = {"class_type": t, "inputs": inputs}
        return [k, 0]

    model = N("m_unet", "UNETLoader", unet_name=UNET, weight_dtype="default")
    if float(E("FH_EMA", "1.0")) > 0:                 # turbo/EMA LoRA (8-step look); 0 = off for more-step runs
        model = N("m_ema", "LoraLoaderModelOnly", model=model, lora_name=EMA, strength_model=float(E("FH_EMA", "1.0")))
    model = N("m_people", "LoraLoaderModelOnly", model=model, lora_name=PEOPLE, strength_model=0.8)
    clip = N("m_clip", "CLIPLoader", clip_name=CLIP, type="minimax", device="default")
    vvae = N("m_vvae", "VAELoader", vae_name=VVAE)
    avae = N("m_avae", "VAELoader", vae_name=AVAE)
    patch = N("m_patch", "ModelPatchLoader", name=PATCH)

    kind = E("FH_CTRL", "depth")              # depth | pose | both | none (free motion, no control video)
    ctrl = None
    if kind != "none":
        vid = N("c_video", "LoadVideo", file=E("FH_CTRL_VIDEO", "fight_ctrl_v001.mp4"))
        comps = N("c_comps", "GetVideoComponents", video=vid)
        frames = N("c_trim", "ImageFromBatch", image=comps, batch_index=0, length=L)
    if kind in ("depth", "both"):
        dam = N("c_dam", "LoadVideoDepthAnythingModel", model="video_depth_anything_vits.pth")
        d = N("c_depth", "VideoDepthAnythingProcess", vda_model=dam, images=frames, input_size=518, max_res=max(W, H), precision="fp32")
        ctrl = N("c_depth_img", "VideoDepthAnythingOutput", depths=d, colormap="gray")
        ctrl = N("c_depth_rs", "ImageScale", image=ctrl, upscale_method="lanczos", width=W, height=H, crop="center")
    if kind in ("pose", "both"):
        dw = N("c_dw", "DWPreprocessor", image=frames, detect_hand="enable", detect_body="enable", detect_face="disable", resolution=1024,
               bbox_detector="yolox_l.onnx", pose_estimator="dw-ll_ucoco_384_bs5.torchscript.pt")
        dw = N("c_dw_rs", "ImageScale", image=dw, upscale_method="lanczos", width=W, height=H, crop="center")
        ctrl = dw if ctrl is None else N("c_mix", "ImageBlend", image1=ctrl, image2=dw, blend_factor=1.0, blend_mode="screen")
    if ctrl is not None:
        N("c_preview", "SaveImage", images=N("c_pick", "ImageFromBatch", image=ctrl, batch_index=60, length=1), filename_prefix=f"character_ref_fight/{tag}_ctrl")
        model = N("c_apply", "MiniMaxH3FunControlNetApply", model=model, model_patch=patch, vae=vvae, strength=float(E("FH_STRENGTH", "0.8")),
                  start_percent=0.0, end_percent=float(E("FH_END", "0.8")), control_video=ctrl)

    refs = {}
    for i, name in enumerate(E("FH_REFS", REFS).split(",")):
        refs[f"ref_images.ref_image_{i}"] = N(f"r_{i}", "LoadImage", image=name)
    N("s_ref", "MiniMaxH3ReferenceToVideo", clip=clip, vae=vvae, audio_vae=avae, prompt=prompt, width=W, height=H, length=L,
      ref_image_size=E("FH_REF_SIZE", "max"), **refs)
    steps = int(E("FH_STEPS", "8"))
    N("s_t8", "MiniMaxH3DualClockSamplerT8", model=model, av_latent=["s_ref", 1], steps=steps, shift_video=12.0, shift_audio=3.0,
      sampler_name="dual_clock_euler", scheduler="beta")
    guider = N("s_guider", "BasicGuider", model=["s_t8", 0], conditioning=["s_ref", 0])
    noise = N("s_noise", "RandomNoise", noise_seed=int(E("FH_SEED", "20261013")))
    N("s_sample", "SamplerCustomAdvanced", noise=noise, guider=guider, sampler=["s_t8", 1], sigmas=["s_t8", 2], latent_image=["s_ref", 1])
    img = N("o_dec", "VAEDecode", samples=["s_sample", 1], vae=vvae)
    aud = N("o_adec", "VAEDecodeAudio", samples=["s_sample", 1], vae=avae)
    N("o_save", "VHS_VideoCombine", images=img, audio=aud, frame_rate=24, loop_count=0, filename_prefix=f"porsche_inserts/{tag}",
      format="video/h264-mp4", pix_fmt="yuv420p", crf=17, save_metadata=False, trim_to_audio=False, pingpong=False, save_output=True)
    return g, tag, dict(W=W, H=H, L=L, steps=steps, ctrl=kind, strength=E("FH_STRENGTH", "0.8"), end=E("FH_END", "0.8"))


if __name__ == "__main__":
    g, tag, meta = build()
    json.dump(g, open(os.path.join(HERE, f"api_{tag}.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    r = api("/prompt", {"prompt": g, "client_id": "p911-" + uuid.uuid4().hex[:6]})
    if r.get("node_errors") or "error" in r:
        print("SUBMIT ERROR", json.dumps(r, indent=1)[:4000]); sys.exit(3)
    pid = r["prompt_id"]; t0 = time.time(); print("queued", pid, meta, flush=True)
    while True:
        time.sleep(15)
        h = api(f"/history/{pid}")
        if pid in h:
            st = h[pid]["status"]; m = {x[0]: x[1] for x in st.get("messages", [])}
            ex = (m.get("execution_success", m.get("execution_error", {})).get("timestamp", 0) - m.get("execution_start", {}).get("timestamp", 0)) / 1000
            print(f"done {st.get('status_str')} exec {ex:.0f}s wall {time.time() - t0:.0f}s", flush=True)
            if "execution_error" in m:
                print(json.dumps(m["execution_error"])[:3000])
            for nid, o in h[pid].get("outputs", {}).items():
                for f in o.get("gifs", []) + o.get("images", []):
                    print("output", nid, f.get("fullpath") or f"{f.get('subfolder')}/{f.get('filename')}")
            json.dump(h[pid], open(os.path.join(HERE, f"history_{tag}.json"), "w"), indent=1)
            break

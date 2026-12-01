"""the driver H3 inserts 24 -> 30 fps with RIFE 4.9 (x5 = 120 fps, keep every 4th = 30 fps exactly), queued on ComfyUI.
  python rife30.py entry profile window shift brake  -> <COMFY_OUTPUT>/p911_rife/<name>_00001.mp4"""
import json, sys, urllib.request
for name in sys.argv[1:]:
    g = {
        '1': {'class_type': 'VHS_LoadVideo', 'inputs': {'video': f'p911_night_{name}.mp4', 'force_rate': 0, 'custom_width': 0, 'custom_height': 0,
                                                        'frame_load_cap': 0, 'skip_first_frames': 0, 'select_every_nth': 1, 'format': 'AnimateDiff'}},
        '2': {'class_type': 'RIFE VFI', 'inputs': {'ckpt_name': 'rife49.pth', 'frames': ['1', 0], 'clear_cache_after_n_frames': 10, 'multiplier': 5,
                                                   'fast_mode': False, 'ensemble': True, 'scale_factor': 1.0, 'dtype': 'float32', 'torch_compile': False, 'batch_size': 1}},
        '3': {'class_type': 'VHS_SelectEveryNthImage', 'inputs': {'images': ['2', 0], 'select_every_nth': 4, 'skip_first_images': 0}},
        '4': {'class_type': 'VHS_VideoCombine', 'inputs': {'images': ['3', 0], 'frame_rate': 30, 'loop_count': 0, 'filename_prefix': f'p911_rife/{name}',
                                                           'format': 'video/h264-mp4', 'pix_fmt': 'yuv420p', 'crf': 14, 'save_metadata': False,
                                                           'trim_to_audio': False, 'pingpong': False, 'save_output': True}}}
    r = urllib.request.urlopen(urllib.request.Request('http://127.0.0.1:8188/prompt', json.dumps({'prompt': g}).encode(), {'Content-Type': 'application/json'}))
    print(name, json.loads(r.read())['prompt_id'], flush=True)

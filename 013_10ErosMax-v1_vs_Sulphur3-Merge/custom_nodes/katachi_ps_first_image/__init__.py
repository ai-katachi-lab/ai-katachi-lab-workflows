"""1本目の画像（I2V）を ComfyUI の画面でアップロードして使う部品。MIT License.

・H3PSFirstImage … 画像の欄（アップロードできる）。「自動」なら ComfyUI の input/ でいちばん新しい画像を使う。
                   画像の縦横比から動画の大きさ（width・height）を決め、画像をその比率に中央で切り抜いて渡す。
                   素材箱の続き（2本目から）は、続ける元の動画と同じ大きさにする（画像がなくても進む）。
"""
import hashlib
import os
import subprocess

import numpy as np
import torch
from PIL import Image, ImageOps

import folder_paths

AUTO = "自動（いちばん新しい画像）"
EXTS = (".png", ".jpg", ".jpeg", ".webp")
BIN_SUBDIR = "minimax_h3_bins"
INITIAL_ID = "[INITIAL_GENERATION]"
SKIP_FILES = {"example.png"}   # ComfyUI に最初から入っている見本の画像は使わない
UPLOAD_HELP = ("I2V の画像がありません。「最初の画像（ここでアップロード）」の部品の「choose file to upload」で画像を選んでから、"
               "もう一度「実行する」を押してください。")


def _input_images():
    folder = folder_paths.get_input_directory()
    return sorted(f for f in os.listdir(folder)
                  if os.path.isfile(os.path.join(folder, f)) and f.lower().endswith(EXTS) and f not in SKIP_FILES)


def _newest_image():
    folder = folder_paths.get_input_directory()
    files = _input_images()
    return max(files, key=lambda f: os.path.getmtime(os.path.join(folder, f))) if files else None


def _resolve(image):
    return _newest_image() if image == AUTO else image


def _is_initial(clip_id):
    text = (clip_id or "").strip()
    return (not text) or text == INITIAL_ID


def _safe_name(text):
    return "".join(c for c in (text or "") if c.isalnum() or c in ("_", "-", " ")).strip()


def _size_for(width, height, megapixels, multiple, max_long, max_short):
    import math
    scale = math.sqrt(megapixels * 1024 * 1024 / (width * height))
    w = max(multiple, round(width * scale / multiple) * multiple)
    h = max(multiple, round(height * scale / multiple) * multiple)
    shrink = min(1.0, max_long / max(w, h), max_short / min(w, h))
    if shrink < 1.0:
        w = max(multiple, int(w * shrink) // multiple * multiple)
        h = max(multiple, int(h * shrink) // multiple * multiple)
    return int(w), int(h)


def _bin_video_size(project_name, clip_id):
    clip_dir = os.path.join(folder_paths.get_output_directory(), BIN_SUBDIR, _safe_name(project_name) or "Default_Project", clip_id)
    if not os.path.isdir(clip_dir):
        return None
    video = next((os.path.join(clip_dir, f) for f in sorted(os.listdir(clip_dir)) if f.startswith("video.")), None)
    if not video:
        return None
    result = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
                             "-of", "csv=p=0", video], capture_output=True, text=True)
    try:
        w, h = (int(x) for x in result.stdout.strip().split(",")[:2])
        return w, h
    except Exception:
        return None


def _load(name):
    with Image.open(folder_paths.get_annotated_filepath(name)) as picture:
        return ImageOps.exif_transpose(picture).convert("RGB")


def _crop_to(picture, width, height):
    w, h = picture.size
    target = width / height
    if abs((w / h) / target - 1) < 0.002:
        return picture
    if w / h > target:
        new_w, new_h = round(h * target), h
    else:
        new_w, new_h = w, round(w / target)
    left, top = (w - new_w) // 2, (h - new_h) // 2
    return picture.crop((left, top, left + new_w, top + new_h))


class H3PSFirstImage:
    CATEGORY = "KatachiLab PrefixStream"
    RETURN_TYPES = ("IMAGE", "INT", "INT", "STRING")
    RETURN_NAMES = ("image", "width", "height", "size_text")
    FUNCTION = "run"

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "image": ([AUTO] + _input_images(), {"image_upload": True,
                          "tooltip": "1本目の最初のフレーム。「自動」はいちばん新しい画像（アップロードした画像）を使います。"}),
                "project_name": ("STRING", {"default": "h3ps"}),
                "megapixels": ("FLOAT", {"default": 0.40, "min": 0.05, "max": 4.0, "step": 0.01}),
                "multiple": ("INT", {"default": 32, "min": 16, "max": 128}),
                "max_long_edge": ("INT", {"default": 1344, "min": 64, "max": 4096}),
                "max_short_edge": ("INT", {"default": 768, "min": 64, "max": 4096}),
            },
            "optional": {"source_clip_id": ("STRING", {"forceInput": True})},
        }

    @classmethod
    def IS_CHANGED(cls, image, **kwargs):
        name = _resolve(image)
        if not name:
            return "none"
        path = folder_paths.get_annotated_filepath(name)
        return f"{name}:{os.path.getmtime(path) if os.path.exists(path) else 0}"

    @classmethod
    def VALIDATE_INPUTS(cls, image, **kwargs):
        if image == AUTO or folder_paths.exists_annotated_filepath(image):
            return True
        return f"画像が見つかりません: {image}"

    def run(self, image, project_name, megapixels, multiple, max_long_edge, max_short_edge, source_clip_id=None):
        name = _resolve(image)
        picture = _load(name) if name else None
        if _is_initial(source_clip_id):
            if picture is None:
                raise ValueError(UPLOAD_HELP)
            width, height = _size_for(*picture.size, megapixels, multiple, max_long_edge, max_short_edge)
            print(f"[PrefixStream] 1本目の画像: {name}（{picture.size[0]}x{picture.size[1]}）→ 動画 {width}x{height}")
        else:
            size = _bin_video_size(project_name, source_clip_id)
            if size:
                width, height = size
            elif picture is not None:
                width, height = _size_for(*picture.size, megapixels, multiple, max_long_edge, max_short_edge)
            else:
                raise ValueError(f"続ける元（{source_clip_id}）の動画の大きさがわかりません。" + UPLOAD_HELP)
            print(f"[PrefixStream] {source_clip_id} の続き → 動画 {width}x{height}（前の1本と同じ大きさ）")
            if picture is None:
                return (None, width, height, f"{width}x{height}")
        picture = _crop_to(picture, width, height)
        array = np.array(picture).astype(np.float32) / 255.0
        return (torch.from_numpy(array)[None,], width, height, f"{width}x{height}")


NODE_CLASS_MAPPINGS = {"H3PSFirstImage": H3PSFirstImage}
NODE_DISPLAY_NAME_MAPPINGS = {"H3PSFirstImage": "最初の画像（ここでアップロード）"}

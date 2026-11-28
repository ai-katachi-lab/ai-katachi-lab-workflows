# AIカタチラボの小さなノード（一言の欄・貼り付け欄・任意の画像の欄）。MIT License.
import hashlib
import json
import os

import numpy as np
import torch
from PIL import Image, ImageOps

import folder_paths
IDEA_EXAMPLES = [
    "例：晴れた初夏の午前、海の見える坂の上で、女性が自転車にまたがり、海を見下ろしてから漕ぎ出す。風と波の音だけ、BGMなし。",
    "例：前の場面の続き。海の見える坂道を女性が自転車で一気に下る。風で髪が揺れ、笑顔で「気持ちいい！」と言う。カメラは横から並走する。風と波の音だけ、BGMなし。",
    "例：前の場面の続き。坂の下で自転車を止め、海を眺めて「やっぱり、ここの景色好きだなあ」と言う。風と波の音だけ、BGMなし。",
]
SCENE_NOTE = "（画像から始まる場面です。その画像の場面で起きること・セリフ・カメラ・音を書きます）"


class _H3DailyIdea:
    CLIP = 1
    CONTINUE = False
    CATEGORY = "KatachiLab"
    RETURN_TYPES = ("STRING",)
    RETURN_NAMES = ("idea",)
    FUNCTION = "run"

    @classmethod
    def INPUT_TYPES(cls):
        if cls.CONTINUE:
            example = IDEA_EXAMPLES[1] if cls.CLIP % 2 == 0 else IDEA_EXAMPLES[2]
        else:
            example = IDEA_EXAMPLES[0] + ("" if cls.CLIP == 1 else "\n" + SCENE_NOTE)
        return {"required": {"text": ("STRING", {"multiline": True, "default": "", "placeholder": example})}}

    def run(self, text):
        text = (text or "").strip()
        if not text:
            raise ValueError(
                f"クリップ{self.CLIP}の一言が空です。薄い文字の例を参考に、このクリップで起きることを書いてから「実行する」を押してください。"
            )
        return (text,)


# 画像から始まるクリップのプロンプトの1行目（H3 公式ガイドの定型文）。番号はクリップごとに1から数えるので、どのクリップでも Picture 1・Shot 1 です。
ALIGN_LINE = "For the target video, at 0.00 seconds into the target video, Picture 1 (from Shot 1) is fully referenced."


def clip_starts_with_image(api_prompt, clip_number):
    # 動画のワークフローの Extender のクリップカードに、最初の画像（Replace First）が入っているか。分からないときは None。
    for node in (api_prompt or {}).values():
        if not isinstance(node, dict) or node.get("class_type") != "MiniMaxH3Extender":
            continue
        try:
            clips = json.loads((node.get("inputs") or {}).get("clips_json") or "").get("clips") or []
        except Exception:
            return None
        if not 1 <= int(clip_number) <= len(clips):
            return None
        clip = clips[int(clip_number) - 1]
        return clip.get("first_source") != "previous_clip" and bool(clip.get("first_frame"))
    return None


class H3DailyPastePrompt:
    CATEGORY = "KatachiLab"
    RETURN_TYPES = ("STRING",)
    RETURN_NAMES = ("prompt",)
    FUNCTION = "run"

    @classmethod
    def INPUT_TYPES(cls):
        return {"required": {
            "clip_number": ("INT", {"default": 1, "min": 1, "max": 6}),
            "prompt": ("STRING", {"multiline": True, "default": "", "placeholder": (
                "プロンプト作りのワークフローで「実行する」を押したあと、同じ番号の「クリップNのプロンプト（できあがり）」の文章を"
                "全部コピーして、ここに貼ります。"
            )}),
        }, "hidden": {"api_prompt": "PROMPT"}}

    @classmethod
    def IS_CHANGED(cls, **kwargs):
        # クリップカードの画像を入れた／外しただけでも冒頭の1行を付け直せるよう、毎回作り直します（文字の処理だけなので一瞬です）。
        return float("nan")

    def run(self, clip_number, prompt, api_prompt=None):
        text = (prompt or "").strip()
        if not text:
            raise ValueError(
                f"クリップ{clip_number}のプロンプトが空です。プロンプト作りのワークフローの"
                f"「クリップ{clip_number}のプロンプト（できあがり）」をここに貼ってから「実行する」を押してください。"
            )
        # プロンプトに冒頭の1行がないときは、自動で足します。
        # FL2VA では「前の続き」（⛓Prev）のクリップも、前のクリップの最後のほうの1枚を最初のフレームにして始まるので、どのクリップにも付けます。
        if "is fully referenced" not in text[:400]:
            text = ALIGN_LINE + "\n\n" + text
            print(f"[KatachiLab] クリップ{clip_number}: 冒頭の1行を足しました。")
        return (text,)


# 色・線が少しずつ濃くなるのを抑える1文（どのクリップにも入れます）。「最初のフレーム」はそのクリップの始まりです。
LOOK_LINE = (
    "Throughout the whole video, keep exactly the same color palette, saturation, contrast, brightness "
    "and line thickness as the opening frame; colors never become more saturated or contrasty, "
    "and lines never become thicker or darker."
)
BODY_END_MARKER = "overall_soundscape:"


def add_look_line(text):
    if "line thickness as the opening frame" in text:
        return text
    at = text.find(BODY_END_MARKER)
    if at < 0:
        return text.rstrip() + "\n\n" + LOOK_LINE
    # 本文（integrated_multimodal_description）の最後に入れます。
    return text[:at].rstrip() + " " + LOOK_LINE + "\n\n" + text[at:]


def strip_align_line(text):
    first, _, rest = text.partition("\n")
    if "is fully referenced" in first:
        return rest.lstrip("\n")
    return text


class H3DailyFinishPrompt:
    # プロンプト作りの書き手の文章に、冒頭の1行（Picture 1 …）と、色・線を保つ1文を足します。
    CATEGORY = "KatachiLab"
    RETURN_TYPES = ("STRING",)
    RETURN_NAMES = ("prompt",)
    FUNCTION = "run"

    @classmethod
    def INPUT_TYPES(cls):
        return {"required": {
            "text": ("STRING", {"forceInput": True}),
            "add_opening_line": ("BOOLEAN", {"default": True, "label_on": "冒頭の1行を付ける", "label_off": "付けない"}),
            "keep_look": ("BOOLEAN", {"default": True, "label_on": "色・線を保つ1文を付ける", "label_off": "付けない"}),
        }}

    def run(self, text, add_opening_line, keep_look):
        text = (text or "").strip()
        if keep_look:
            text = add_look_line(text)
        if add_opening_line:
            # 書き手が書いた冒頭の1行（<Picture 1> (from [Shot 1]) の形）は、公式ガイドの形にそろえます。
            text = ALIGN_LINE + "\n\n" + strip_align_line(text)
        return (text,)


NO_IMAGE = "（なし）"


class H3DailyOptionalImage:
    # プロンプト作り用の「画像（任意）」の欄。（なし）のままなら画像なし（前の続き）として扱います。
    CATEGORY = "KatachiLab"
    RETURN_TYPES = ("IMAGE", "BOOLEAN")
    RETURN_NAMES = ("image", "has_image")
    FUNCTION = "run"

    @classmethod
    def INPUT_TYPES(cls):
        input_dir = folder_paths.get_input_directory()
        files = sorted(
            f for f in os.listdir(input_dir)
            if os.path.isfile(os.path.join(input_dir, f)) and f.lower().endswith((".png", ".jpg", ".jpeg", ".webp"))
        )
        return {"required": {"image": ([NO_IMAGE] + files, {"image_upload": True})}}

    def run(self, image):
        if image == NO_IMAGE:
            return (torch.zeros((1, 64, 64, 3)), False)
        with Image.open(folder_paths.get_annotated_filepath(image)) as picture:
            picture = ImageOps.exif_transpose(picture).convert("RGB")
            array = np.array(picture).astype(np.float32) / 255.0
        return (torch.from_numpy(array)[None,], True)

    @classmethod
    def IS_CHANGED(cls, image):
        if image == NO_IMAGE:
            return NO_IMAGE
        with open(folder_paths.get_annotated_filepath(image), "rb") as handle:
            return hashlib.sha256(handle.read()).hexdigest()

    @classmethod
    def VALIDATE_INPUTS(cls, image):
        if image == NO_IMAGE or folder_paths.exists_annotated_filepath(image):
            return True
        return f"画像が見つかりません: {image}"


class H3DailyPickReference:
    # 画像を入れたクリップは「その画像の説明」、入れていないクリップは「前の場面の続き」を書き手に渡します。
    # 使わないほうは計算しません（画像がなければ、画像の説明の LLM は動きません）。
    CATEGORY = "KatachiLab"
    RETURN_TYPES = ("STRING", "STRING")
    RETURN_NAMES = ("reference", "scene_caption")
    FUNCTION = "run"

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "has_image": ("BOOLEAN", {"forceInput": True}),
                "new_scene_intro": ("STRING", {"default": ""}),
                "continue_intro": ("STRING", {"default": ""}),
            },
            "optional": {
                "image_caption": ("STRING", {"forceInput": True, "lazy": True}),
                "previous_caption": ("STRING", {"forceInput": True, "lazy": True}),
            },
        }

    def check_lazy_status(self, has_image, new_scene_intro, continue_intro, image_caption=None, previous_caption=None):
        if has_image:
            return ["image_caption"] if image_caption is None else []
        return ["previous_caption"] if previous_caption is None else []

    def run(self, has_image, new_scene_intro, continue_intro, image_caption=None, previous_caption=None):
        if has_image:
            caption = (image_caption or "").strip()
            return (f"{new_scene_intro} {caption}".strip(), caption)
        caption = (previous_caption or "").strip()
        return (f"{continue_intro} {caption}".strip(), caption)


class H3DailyContinueReference:
    # PrefixStream 版：2本目以降は画像を入れないので、いつも「前の場面の続き」を書き手に渡します。
    CATEGORY = "KatachiLab"
    RETURN_TYPES = ("STRING", "STRING")
    RETURN_NAMES = ("reference", "scene_caption")
    FUNCTION = "run"

    @classmethod
    def INPUT_TYPES(cls):
        return {"required": {
            "continue_intro": ("STRING", {"default": ""}),
            "previous_caption": ("STRING", {"forceInput": True}),
        }}

    def run(self, continue_intro, previous_caption):
        caption = (previous_caption or "").strip()
        return (f"{continue_intro} {caption}".strip(), caption)


NODE_CLASS_MAPPINGS = {
    "H3DailyContinueReference": H3DailyContinueReference,
    "H3DailyPastePrompt": H3DailyPastePrompt,
    "H3DailyOptionalImage": H3DailyOptionalImage,
    "H3DailyPickReference": H3DailyPickReference,
    "H3DailyFinishPrompt": H3DailyFinishPrompt,
}
NODE_DISPLAY_NAME_MAPPINGS = {
    "H3DailyContinueReference": "書き手に渡す説明（前の続き）",
    "H3DailyPastePrompt": "クリップのプロンプト（ここに貼る）",
    "H3DailyOptionalImage": "クリップの画像（任意）",
    "H3DailyPickReference": "書き手に渡す説明（画像あり／前の続き）",
    "H3DailyFinishPrompt": "プロンプトの仕上げ（冒頭の1行・色を保つ1文）",
}
for _n in range(1, 7):
    # 画像から始まるクリップ用（H3DailyIdeaClipN）と、前の続きのクリップ用（H3DailyIdeaClipNCont）。薄い文字の例だけが違います。
    for _cont in (False, True):
        _cls = type(f"H3DailyIdeaClip{_n}{'Cont' if _cont else ''}", (_H3DailyIdea,), {"CLIP": _n, "CONTINUE": _cont})
        NODE_CLASS_MAPPINGS[_cls.__name__] = _cls
        NODE_DISPLAY_NAME_MAPPINGS[_cls.__name__] = f"クリップ{_n}の一言" + ("（前の続き）" if _cont else "")

"""「Irodori の声で話す」ワークフロー用の小さなノード（AIカタチラボ、MIT License）。

・H3TalkVoiceMake   … 声づくり：★セリフを Irodori-TTS で読み、声の候補を3つ作る（2本目からは1本目に選んだ声を手本にする）
・H3TalkVoicePick   … 声づくり：候補から番号で1つ選び、その本の声として残す（長さと、動画の長さを表示）
・H3TalkPlan        … ③：次に作る本（何本目か・カットか続きか・動かす画像・声・動画の長さ）を自動で決める
・H3TalkVoiceLock   … ③：C のとき、選んだ声を動画の音として固定する（H3 は映像だけを作る）
・H3TalkRestoreVoice… ③：C のとき、できた動画の声の部分を Irodori の元の声に戻す
・H3TalkRecord      … ③：できた1本を「何本目」として記録する
・H3TalkJoin        … ⑤：A・C それぞれの1〜N本目を1本の動画につなぐ

声を固定するしくみは ComfyUI 本体の MiniMax H3 の音声・映像の noise mask（本体の機能）だけで作っています。
"""
import datetime
import json
import math
import os
import shutil
import subprocess
import time

import numpy as np
import torch

import folder_paths

HERE = os.path.dirname(os.path.abspath(__file__))
FPS = 24
AUDIO_TICKS_PER_FRAME = 5.0 / 3.0  # H3 の音声 latent は 1秒 40 コマ（映像 24 コマ）
MIN_FRAMES = 124                    # H3 の学習範囲の下限（約5.2秒）
MAX_FRAMES = 345
TAIL_SECONDS = 0.4                  # 声のあとに残す余白（言い終わりの口が閉じるまで）
MODES = {"C 声をそのまま（Irodori の声）": "C", "A 声なし（H3 が声も作る）": "A"}
MODE_LABELS = {"C": "C（Irodori の声そのまま）", "A": "A（H3 任せ）"}
LINK_CUT, LINK_CONT = "カット", "続き"
AUTO = "自動（次の1本）"
VOICE_COUNT = 3


def _config():
    try:
        with open(os.path.join(HERE, "config.json"), encoding="utf-8") as handle:
            return json.load(handle)
    except Exception:
        return {}


def _clip_count():
    return int(_config().get("clip_count", 4))


def _cont_frames():
    return int(_config().get("continuation_frames", 39))


def _root():
    return os.path.join(folder_paths.get_output_directory(), "h3talk")


def _voice_dir(number):
    return os.path.join(_root(), "voice", f"clip{number}")


def _chosen_path(number):
    return os.path.join(_root(), "voice", "chosen", f"clip{number}.wav")


def _state_path():
    return os.path.join(_root(), "state.json")


def _now():
    return datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9)))


def _stamp():
    return _now().strftime("%Y%m%d_%H%M%S")


def align_frames(n):
    n = max(5, int(n))
    while n % 17 != 5:
        n += 1
    return n


def frames_for_voice(voice_seconds, start_frame):
    """声が入りきる、いちばん短い H3 の長さ（124, 141, 158 … フレーム）。"""
    need = start_frame + math.ceil((voice_seconds + TAIL_SECONDS) * FPS)
    frames = max(MIN_FRAMES, align_frames(need))
    return min(frames, MAX_FRAMES)


# ---------- 音声ファイル ----------
def _read_wav(path):
    import soundfile as sf
    data, rate = sf.read(path, dtype="float32", always_2d=True)  # [L, C]
    waveform = torch.from_numpy(data.T.copy())[None]               # [1, C, L]
    return {"waveform": waveform, "sample_rate": int(rate)}


def _write_wav(audio, path):
    import soundfile as sf
    os.makedirs(os.path.dirname(path), exist_ok=True)
    wave = audio["waveform"][0].detach().cpu().float().numpy().T  # [L, C]
    temp = path + ".tmp.wav"
    sf.write(temp, wave, int(audio["sample_rate"]), subtype="PCM_16")
    os.replace(temp, path)


def _seconds(audio):
    return audio["waveform"].shape[-1] / float(audio["sample_rate"])


def _resample(waveform, src, dst):
    if int(src) == int(dst):
        return waveform
    import comfy.audio
    return comfy.audio.resample(waveform, int(src), int(dst))


def _silence(seconds=0.1, rate=48000):
    return {"waveform": torch.zeros(1, 1, max(1, int(seconds * rate))), "sample_rate": rate}


def _audio_ui(paths):
    out = []
    base = folder_paths.get_output_directory()
    for path in paths:
        rel = os.path.relpath(os.path.dirname(path), base)
        out.append({"filename": os.path.basename(path), "subfolder": rel, "type": "output"})
    return out


def _length_text(seconds, start_frame):
    frames = frames_for_voice(seconds, start_frame)
    head = "" if start_frame == 0 else f"前の続き {start_frame / FPS:.1f}秒＋"
    return frames, f"声 {seconds:.1f}秒 → 動画 {frames}フレーム（{head}約{frames / FPS:.1f}秒）"


# ---------- 声づくり ----------
def _irodori_generate(**kwargs):
    import nodes as comfy_nodes
    cls = comfy_nodes.NODE_CLASS_MAPPINGS.get("IrodoriTTSGenerate")
    if cls is None:
        raise RuntimeError("Irodori TTS のノード（ComfyUI-IrodoriTTS）が読み込まれていません。custom_nodes に入れて、ComfyUI を起動し直してください。")
    result = cls.execute(**kwargs)
    args = getattr(result, "args", None)
    if args is None and isinstance(result, dict):
        args = result.get("result")
    if args is None and isinstance(result, (tuple, list)):
        args = result
    return args[0]


class H3TalkVoiceMake:
    """★セリフを Irodori-TTS（v4.1-Small）で読み、声の候補を3つ作る。"""
    CATEGORY = "H3 話す"
    RETURN_TYPES = ("STRING", "INT", "AUDIO", "AUDIO", "AUDIO", "STRING")
    RETURN_NAMES = ("saved", "clip_number", "audio_1", "audio_2", "audio_3", "info")
    FUNCTION = "run"
    OUTPUT_NODE = True

    @classmethod
    def INPUT_TYPES(cls):
        count = _clip_count()
        optional = {f"line_{n}": ("STRING", {"forceInput": True}) for n in range(1, count + 1)}
        optional["caption"] = ("STRING", {"forceInput": True})
        return {
            "required": {
                "clip": ([f"{n}本目" for n in range(1, count + 1)], {"tooltip": "何本目の声を作るか"}),
                "seed": ("INT", {"default": 1, "min": 0, "max": 2 ** 31 - 1, "tooltip": "候補は seed, seed+1, seed+2 で作ります"}),
                "reference": (["自動（2本目からは1本目の声を手本にする）", "使わない（説明文だけで作る）"],),
                "steps": ("INT", {"default": 40, "min": 10, "max": 100}),
            },
            "optional": optional,
        }

    def run(self, clip, seed, reference, steps, caption=None, **lines):
        number = int(clip.replace("本目", ""))
        line = (lines.get(f"line_{number}") or "").strip()
        if not line:
            raise ValueError(f"「★セリフ{number}」が空です。{number}本目のセリフを書いてください。")
        caption = (caption or "").strip()
        if not caption:
            raise ValueError("「★声の説明文」が空です。声の感じ（年齢・高さ・話し方）を書いてください。")
        ref_audio, ref_note = None, "手本なし（説明文だけ）"
        if number > 1 and reference.startswith("自動"):
            first = _chosen_path(1)
            if os.path.isfile(first):
                ref_audio = _read_wav(first)
                ref_note = "1本目に選んだ声を手本にしました"
            else:
                ref_note = "⚠ 1本目の声がまだ選ばれていないので、説明文だけで作りました"
        folder = _voice_dir(number)
        latest = os.path.join(folder, "latest")
        if os.path.isdir(latest) and os.listdir(latest):
            os.makedirs(os.path.join(folder, "archive"), exist_ok=True)
            shutil.move(latest, os.path.join(folder, "archive", _stamp()))
        os.makedirs(latest, exist_ok=True)
        paths, notes, audios = [], [], []
        start = 0 if self._link(number) == LINK_CUT else _cont_frames()
        for k in range(VOICE_COUNT):
            audio = _irodori_generate(
                mode="text_caption_reference" if ref_audio is not None else "text_caption",
                text=line, seed=seed + k, steps=steps, cfg_text=3.0, cfg_reference=5.0, cfg_caption=3.0,
                seconds=0.0, duration_scale=1.0, device="auto", precision="fp32", codec_device="cpu",
                allow_download=True, caption=caption, reference_audio=ref_audio,
                unload_after_generate=(k == VOICE_COUNT - 1), model_name="Irodori-TTS-v4.1-Small")
            path = os.path.join(latest, f"{k + 1}.wav")
            _write_wav(audio, path)
            paths.append(path)
            audios.append(_read_wav(path))
            _, text = _length_text(_seconds(audio), start)
            notes.append(f"{k + 1}番：{text}")
        with open(os.path.join(latest, "info.json"), "w", encoding="utf-8") as handle:
            json.dump({"line": line, "caption": caption, "seed": seed, "reference": ref_note,
                       "made": _now().strftime("%Y-%m-%d %H:%M")}, handle, ensure_ascii=False, indent=2)
        info = f"{number}本目の声を {VOICE_COUNT} つ作りました（{ref_note}）。\nセリフ：{line}\n" + "\n".join(notes)
        if number == 1:
            info += "\n※ 1本目で選んだ声は、2本目からの声の手本になります。"
        print("[H3 話す] " + info)
        return {"ui": {"text": [info]}, "result": (latest, number, *audios, info)}

    @staticmethod
    def _link(number):
        links = _config().get("links") or []
        return links[number - 1] if 0 < number <= len(links) else LINK_CUT


class H3TalkVoicePick:
    """声の候補から番号で1つ選んで、その本の声にする（③ が自動で使います）。"""
    CATEGORY = "H3 話す"
    RETURN_TYPES = ("AUDIO", "STRING")
    RETURN_NAMES = ("voice", "info")
    FUNCTION = "run"
    OUTPUT_NODE = True

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {"number": ("INT", {"default": 1, "min": 1, "max": VOICE_COUNT, "tooltip": "使う候補の番号（1〜3）"})},
            "optional": {"saved": ("STRING", {"forceInput": True}), "clip_number": ("INT", {"forceInput": True})},
        }

    def run(self, number, saved=None, clip_number=None):
        if not saved or not clip_number:
            raise ValueError("声の候補がありません。先に「声を作る」を実行してください。")
        source = os.path.join(saved, f"{number}.wav")
        if not os.path.isfile(source):
            raise ValueError(f"{number}番の声が見つかりません（{source}）。")
        target = _chosen_path(clip_number)
        os.makedirs(os.path.dirname(target), exist_ok=True)
        shutil.copy2(source, target)
        audio = _read_wav(target)
        start = 0 if H3TalkVoiceMake._link(clip_number) == LINK_CUT else _cont_frames()
        _, text = _length_text(_seconds(audio), start)
        info = f"{clip_number}本目の声＝{number}番に決めました（{text}）。③ はこの声を使います。"
        print("[H3 話す] " + info)
        return {"ui": {"text": [info]}, "result": (audio, info)}


# ---------- ③ 段取り ----------
def _load_state():
    try:
        with open(_state_path(), encoding="utf-8") as handle:
            return json.load(handle)
    except Exception:
        return {}


def _save_state(state):
    os.makedirs(_root(), exist_ok=True)
    temp = _state_path() + ".tmp"
    with open(temp, "w", encoding="utf-8") as handle:
        json.dump(state, handle, ensure_ascii=False, indent=2)
    os.replace(temp, _state_path())


def _parse_links(text, count):
    parts = [p.strip() for p in (text or "").replace("、", ",").split(",") if p.strip()]
    links = []
    for k in range(count):
        word = parts[k] if k < len(parts) else LINK_CUT
        if word not in (LINK_CUT, LINK_CONT):
            raise ValueError(f"つなぎ方は「{LINK_CUT}」か「{LINK_CONT}」で書きます（{k + 1}本目が「{word}」）。")
        links.append(word)
    links[0] = LINK_CUT
    return links


def _pick_start_image(sets_back, number):
    import nodes as comfy_nodes
    picker = comfy_nodes.NODE_CLASS_MAPPINGS.get("H3FlowPick")
    if picker is None:
        raise RuntimeError("H3FlowPick（h3flow）が読み込まれていません。")
    out = picker().run("start", sets_back, number)
    return out["result"][0], out["result"][1]


class H3TalkPlan:
    """次に作る1本を決める：何本目か・カットか続きか・動かす画像・声・動画の長さ。"""
    CATEGORY = "H3 話す"
    RETURN_TYPES = ("IMAGE", "AUDIO", "STRING", "INT", "INT", "INT", "BOOLEAN", "STRING", "STRING")
    RETURN_NAMES = ("start_image", "voice", "clip_selection", "clip_number", "length", "voice_start_frame",
                    "lock_voice", "ticket", "info")
    FUNCTION = "run"
    OUTPUT_NODE = True

    @classmethod
    def INPUT_TYPES(cls):
        count = _clip_count()
        required = {
            "voice_mode": (list(MODES), {"tooltip": "C＝Irodori の声をそのまま動画の音にする／A＝声を入れず H3 に任せる"}),
            "make": ([AUTO] + [f"{n}本目を作り直す" for n in range(1, count + 1)], {"tooltip": "ふだんは自動（次の1本）"}),
            "links": ("STRING", {"default": ",".join(_config().get("links") or [LINK_CUT] * count),
                                 "tooltip": "1本目から順に、カット（新しい動かす画像から）か続き（前の本の続き）"}),
        }
        for n in range(1, count + 1):
            required[f"image{n}_sets_back"] = ("INT", {"default": 0, "min": 0, "max": 999})
            required[f"image{n}_number"] = ("INT", {"default": 1, "min": 1, "max": 5})
        return {"required": required}

    @classmethod
    def IS_CHANGED(cls, **kwargs):
        return float("nan")

    def run(self, voice_mode, make, links, **images):
        count = _clip_count()
        mode = MODES[voice_mode]
        link_list = _parse_links(links, count)
        state = _load_state()
        flow = state.get(mode) or {}
        clips = {int(k): v for k, v in (flow.get("clips") or {}).items()}
        notes = []
        if make == AUTO:
            missing = [n for n in range(1, count + 1) if n not in clips]
            if not missing:
                notes.append(f"{MODE_LABELS[mode]} の {count} 本がそろっているので、新しい流れの1本目から作ります。")
                clips = {}
                missing = [1]
            number = missing[0]
            new_flow = not clips
        else:
            number = int(make.split("本目")[0])
            new_flow = False
        link = link_list[number - 1]
        if link == LINK_CONT:
            parent = clips.get(number - 1)
            if not parent:
                raise ValueError(f"{number}本目は{number - 1}本目の続きです。先に {MODE_LABELS[mode]} の {number - 1}本目を作ってください。")
            clip_selection = parent
            start_frame = _cont_frames()
        else:
            clip_selection = "initial"
            start_frame = 0
        scene_first = number
        while scene_first > 1 and link_list[scene_first - 1] == LINK_CONT:
            scene_first -= 1
        image, image_info = _pick_start_image(images[f"image{scene_first}_sets_back"], images[f"image{scene_first}_number"])
        chosen = _chosen_path(number)
        if os.path.isfile(chosen):
            voice = _read_wav(chosen)
            length, length_text = _length_text(_seconds(voice), start_frame)
        elif mode == "C":
            raise ValueError(f"{number}本目の声がまだ選ばれていません。②-2 声づくりの区画で{number}本目の声を作って選んでください。")
        else:
            voice = _silence()
            length, length_text = MIN_FRAMES, f"⚠ {number}本目の声がないので、動画は {MIN_FRAMES}フレーム（約5.2秒）"
        ticket = json.dumps({"mode": mode, "number": number, "new_flow": new_flow, "parent": clip_selection,
                             "length": length}, ensure_ascii=False)
        how = "カット（動かす画像から）" if link == LINK_CUT else f"続き（{number - 1}本目の最後 {start_frame}フレームを引き継ぐ）"
        lines = [f"{MODE_LABELS[mode]} の {number}本目を作ります：{how}",
                 f"動かす画像：{image_info}" if link == LINK_CUT else f"（動かす画像は{scene_first}本目と同じ。続きでは使いません）",
                 length_text]
        if mode == "C":
            lines.append(f"声は {start_frame}フレーム目（{start_frame / FPS:.1f}秒）から固定し、最後に Irodori の元の声に戻します。")
        else:
            lines.append("声は入れません。H3 がプロンプトのセリフから声も作ります。")
        info = "\n".join(["⚠ " + n for n in notes] + lines)
        print("[H3 話す] " + info.replace("\n", " / "))
        return {"ui": {"text": [info]},
                "result": (image, voice, clip_selection, number, length, start_frame, mode == "C", ticket, info)}


def _unbind(samples):
    if getattr(samples, "is_nested", False):
        return list(samples.unbind())
    if isinstance(samples, (list, tuple)):
        return list(samples)
    raise ValueError("MiniMax H3 の映像と音声の latent ではありません。")


def _pack(video, audio):
    import comfy.nested_tensor
    return comfy.nested_tensor.NestedTensor((video, audio))


def lock_audio_span(latent, audio_vae, audio, start_frame=0, until_end=False):
    """latent の音声のうち、start_frame から声の長さ（until_end なら最後まで）を、声そのものに固定する。"""
    video, target_audio = _unbind(latent["samples"])[:2]
    vae_rate = int(getattr(audio_vae, "audio_sample_rate", 32000))
    waveform = _resample(audio["waveform"][:1].float(), audio["sample_rate"], vae_rate)
    encoded = audio_vae.encode(waveform.movedim(1, -1)).to(target_audio)
    total = target_audio.shape[-1]
    tick0 = int(round(start_frame * AUDIO_TICKS_PER_FRAME))
    if tick0 >= total:
        raise ValueError("声を置く位置が動画の終わりより後ろです。")
    span = min(encoded.shape[-1], total - tick0)
    if until_end and span < total - tick0:
        encoded = torch.nn.functional.pad(encoded, (0, total - tick0 - span))
        span = total - tick0
    new_audio = target_audio.clone()
    new_audio[..., tick0:tick0 + span] = encoded[..., :span]
    old_mask = latent.get("noise_mask")
    if old_mask is not None:
        video_mask, audio_mask = [m.clone() for m in _unbind(old_mask)[:2]]
    else:
        video_mask, audio_mask = torch.ones_like(video), torch.ones_like(new_audio)
    if audio_mask.shape[-1] != total:
        raise ValueError("音声の noise mask の長さが latent と合いません。")
    audio_mask[..., tick0:tick0 + span] = 0.0
    out = dict(latent)
    out["samples"] = _pack(video, new_audio)
    out["noise_mask"] = _pack(video_mask, audio_mask)
    return out, span, encoded.shape[-1]


class H3TalkVoiceLock:
    """C：選んだ声を動画の音として固定する（音声の noise mask を 0 にして、H3 は映像だけを作る）。A のときは何もしない。"""
    CATEGORY = "H3 話す"
    RETURN_TYPES = ("LATENT", "STRING")
    RETURN_NAMES = ("latent", "info")
    FUNCTION = "run"

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {"latent": ("LATENT",), "audio_vae": ("VAE",), "voice": ("AUDIO",),
                         "voice_start_frame": ("INT", {"forceInput": True}), "lock_voice": ("BOOLEAN", {"forceInput": True})},
        }

    def run(self, latent, audio_vae, voice, voice_start_frame, lock_voice):
        if not lock_voice:
            return (latent, "A：声は固定しません（H3 が声も作ります）")
        out, span, full = lock_audio_span(latent, audio_vae, voice, voice_start_frame)
        info = f"C：声を {voice_start_frame}フレーム目から {span / 40:.2f}秒 固定しました"
        if span < full:
            info += f"（声が長いので最後の {(full - span) / 40:.2f}秒 は入りません）"
        print("[H3 話す] " + info)
        return (out, info)


class H3TalkRestoreVoice:
    """C：できた動画の声の部分を、Irodori の元の声（音声の仕組みを通る前の音）に戻す。A のときは何もしない。"""
    CATEGORY = "H3 話す"
    RETURN_TYPES = ("AUDIO",)
    RETURN_NAMES = ("audio",)
    FUNCTION = "run"

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {"full_audio": ("AUDIO",), "trimmed_audio": ("AUDIO",), "voice": ("AUDIO",),
                         "voice_start_frame": ("INT", {"forceInput": True}), "lock_voice": ("BOOLEAN", {"forceInput": True})},
        }

    def run(self, full_audio, trimmed_audio, voice, voice_start_frame, lock_voice):
        if not lock_voice:
            return (trimmed_audio,)
        rate = int(trimmed_audio["sample_rate"])
        out = trimmed_audio["waveform"].clone()
        channels, length = out.shape[1], out.shape[-1]
        cut = full_audio["waveform"].shape[-1] / float(full_audio["sample_rate"]) - length / float(rate)
        start = int(round((voice_start_frame / FPS - max(0.0, cut)) * rate))
        start = max(0, start)
        wave = _resample(voice["waveform"][:1].float(), voice["sample_rate"], rate).to(out)
        if wave.shape[1] != channels:
            wave = wave.mean(dim=1, keepdim=True).expand(1, channels, wave.shape[-1])
        span = min(wave.shape[-1], length - start)
        if span <= 0:
            return (trimmed_audio,)
        fade = min(int(0.01 * rate), span // 2)
        ramp = torch.ones(span, dtype=out.dtype, device=out.device)
        if fade > 0:
            edge = torch.linspace(0.0, 1.0, fade, dtype=out.dtype, device=out.device)
            ramp[:fade] = edge
            ramp[-fade:] = edge.flip(0)
        seg = out[..., start:start + span]
        out[..., start:start + span] = seg * (1 - ramp) + wave[..., :span] * ramp
        print(f"[H3 話す] C：{start / rate:.2f}秒目から {span / rate:.2f}秒 を Irodori の元の声に戻しました")
        return ({"waveform": out, "sample_rate": rate},)


class H3TalkRecord:
    """できた1本を「C の 3本目」のように記録する（⑤ のつなぐ順番と、次に作る本の判断に使います）。"""
    CATEGORY = "H3 話す"
    RETURN_TYPES = ()
    FUNCTION = "run"
    OUTPUT_NODE = True

    @classmethod
    def INPUT_TYPES(cls):
        return {"required": {"ticket": ("STRING", {"forceInput": True}), "clip_id": ("STRING", {"forceInput": True})}}

    def run(self, ticket, clip_id):
        data = json.loads(ticket)
        mode, number = data["mode"], int(data["number"])
        state = _load_state()
        flow = state.get(mode) or {}
        clips = {int(k): v for k, v in (flow.get("clips") or {}).items()}
        if data.get("new_flow") and clips:
            state.setdefault("history", []).append({"mode": mode, "clips": flow.get("clips"), "saved": _stamp()})
            clips = {}
        links = _config().get("links") or []
        clips[number] = clip_id
        later = number + 1
        while later <= len(links) and links[later - 1] == LINK_CONT and later in clips:
            clips.pop(later)  # 作り直した本の続きは、古い本の続きなので作り直しが必要です
            later += 1
        state[mode] = {"clips": {str(k): v for k, v in sorted(clips.items())}, "updated": _stamp()}
        _save_state(state)
        count = _clip_count()
        missing = [n for n in range(1, count + 1) if n not in clips]
        rest = f"次は {missing[0]}本目です。" if missing else f"{count}本そろいました。⑤ でつなげます。"
        info = f"{MODE_LABELS[mode]} の {number}本目として記録しました（{clip_id}）。{rest}"
        print("[H3 話す] " + info)
        return {"ui": {"text": [info]}}


class H3TalkJoin:
    """A か C の 1〜N本目を、記録した順に1本の動画につなぐ。"""
    CATEGORY = "H3 話す"
    RETURN_TYPES = ()
    FUNCTION = "run"
    OUTPUT_NODE = True

    @classmethod
    def INPUT_TYPES(cls):
        return {"required": {"project_name": ("STRING", {"default": "talk"}), "voice_mode": (list(MODES),)}}

    @classmethod
    def IS_CHANGED(cls, **kwargs):
        return float("nan")

    def run(self, project_name, voice_mode):
        mode = MODES[voice_mode]
        clips = {int(k): v for k, v in ((_load_state().get(mode) or {}).get("clips") or {}).items()}
        if not clips:
            raise ValueError(f"{MODE_LABELS[mode]} の動画がまだありません。先に ③ で作ってください。")
        bins = os.path.join(folder_paths.get_output_directory(), "minimax_h3_bins", project_name)
        chain = []
        for number in sorted(clips):
            cdir = os.path.join(bins, clips[number])
            video = next((os.path.join(cdir, f) for f in sorted(os.listdir(cdir)) if f.startswith("video.")), None) if os.path.isdir(cdir) else None
            if not video:
                raise ValueError(f"{number}本目（{clips[number]}）の動画が素材箱にありません。")
            chain.append((number, video))
        count = _clip_count()
        missing = [n for n in range(1, count + 1) if n not in clips]
        out_dir = os.path.join(folder_paths.get_output_directory(), "h3ps_joined")
        os.makedirs(out_dir, exist_ok=True)
        out_path = os.path.join(out_dir, f"talk_{mode}_{len(chain)}clips_{_stamp()}.mp4")
        cmd = ["ffmpeg", "-y", "-loglevel", "error"]
        for _, video in chain:
            cmd += ["-i", video]
        parts = "".join(f"[{i}:v:0][{i}:a:0]" for i in range(len(chain)))
        cmd += ["-filter_complex", f"{parts}concat=n={len(chain)}:v=1:a=1[v][a]", "-map", "[v]", "-map", "[a]",
                "-c:v", "libx264", "-crf", "12", "-preset", "medium", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", out_path]
        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode != 0:
            raise RuntimeError(f"動画をつなげませんでした: {result.stderr[-800:]}")
        info = f"{MODE_LABELS[mode]}：" + " → ".join(f"{n}本目" for n, _ in chain) + " をつなぎました"
        if missing:
            info += f"（⚠ {'・'.join(map(str, missing))}本目はまだありません）"
        print("[H3 話す] " + info)
        name = os.path.basename(out_path)
        entry = {"filename": name, "subfolder": "h3ps_joined", "type": "output"}
        files = [dict(entry, save_as=name, size_mb=round(os.path.getsize(out_path) / 1024 ** 2, 1))]
        return {"ui": {"images": [entry], "animated": (True,), "h3ps_files": files, "text": [info]}}


NODE_CLASS_MAPPINGS = {
    "H3TalkVoiceMake": H3TalkVoiceMake,
    "H3TalkVoicePick": H3TalkVoicePick,
    "H3TalkPlan": H3TalkPlan,
    "H3TalkVoiceLock": H3TalkVoiceLock,
    "H3TalkRestoreVoice": H3TalkRestoreVoice,
    "H3TalkRecord": H3TalkRecord,
    "H3TalkJoin": H3TalkJoin,
}
NODE_DISPLAY_NAME_MAPPINGS = {
    "H3TalkVoiceMake": "声を作る（Irodori-TTS・候補3つ）",
    "H3TalkVoicePick": "声を選ぶ（番号）",
    "H3TalkPlan": "次の1本を決める（何本目・カットか続きか・声・長さ）",
    "H3TalkVoiceLock": "声を動画の音に固定する（C）",
    "H3TalkRestoreVoice": "声を Irodori の元の声に戻す（C）",
    "H3TalkRecord": "できた1本を記録する",
    "H3TalkJoin": "A・C ごとに1〜N本目をつなぐ",
}

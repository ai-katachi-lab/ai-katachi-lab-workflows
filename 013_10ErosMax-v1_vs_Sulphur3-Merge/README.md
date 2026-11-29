# MiniMax H3 の2つのモデルを同じ条件で比べるワークフロー（10Eros Max v1.0 と マージ／PrefixStream × RefMod）

YouTube「AIカタチラボ」の動画で使った [ComfyUI](https://github.com/Comfy-Org/ComfyUI) のワークフローです。1枚の画像と、クリップごとの**一言**（日本語）から、**2つの本体モデルで同じ長い動画**を作って見比べます。一言はローカル LLM が英文のプロンプトにして、A・B に**同じ文章**を貼ります。画像・プロンプト・seed・長さが同じなので、違いは本体モデル（とステップ数）だけです。

- 動画：https://youtu.be/z9lxkrpA_Ys

| | A | B |
|---|---|---|
| 本体モデル | 10Eros Max v1.0（INT8 HQ） | 10Eros Max ＋ Sulphur-3（マージ）（INT8） |
| 生成 | lcm / simple / 8ステップ | lcm / simple / 6ステップ |
| 共通 | 最初の画像・人物の画像（RefMod）・プロンプト・seed・1本の長さ・PrefixStream | ← 同じ |

> **ライセンスについて（必ずお読みください）**
> 本体モデルはどちらも [MiniMax H3 Community License](https://huggingface.co/MiniMaxAI/MiniMax-H3/blob/main/LICENSE) にしたがって配布されています。米国・EU・英国・韓国は対象の地域から外れています。作ったものを公開するときは AI で作ったことを明示してください。年商や地域によって条件が変わるので、使う前にライセンス本文と各配布元のページを確認してください。10Eros Max は LTX 2.3・Wan 2.2・Krea 2 由来の要素も含み、それぞれのライセンスもかかります。マージは元のモデル（Sulphur-3・10Eros Max）と、焼き込まれた LoRA（DMAD：MiniMax H3 Community License、pdmd 4nfe：Apache-2.0）のライセンスに従います。
> このフォルダのワークフロー（JSON）と `custom_nodes/` の3つのノードは MIT ライセンスですが、モデルとほかのカスタムノードにはそれぞれのライセンスが別にかかります。

## 入っているもの

| ファイル | 中身 |
|---|---|
| `4clips_1_プロンプト作り.json` | 一言（4本分）から、A・B に貼る英文のプロンプトを作ります。最初の画像もここでアップロードします |
| `4clips_2A_動画_v1.0.json` | 動画 A（10Eros Max v1.0）。「実行する」1回で1本、続けて押すと続きの1本ができます |
| `4clips_2B_動画_マージ.json` | 動画 B（10Eros Max ＋ Sulphur-3（マージ））。A と同じ文章を貼って、同じ回数押します |
| `7A_つないだ動画を作る_v1.0.json`・`7B_つないだ動画を作る_マージ.json` | A・B それぞれの1本1本を、1本の動画につなぎます |
| `9_RefMod作り.json` | 人物の画像（同じ人物の顔5枚）から RefMod を作ります。最初に1回使います |
| `custom_nodes/katachi_compare_nodes/` | 一言の欄・貼る欄・プロンプトの仕上げ（冒頭の1行・色を保つ1文）のノード |
| `custom_nodes/katachi_ps_tools/` | 何本目かでプロンプトを切り替える・1本をダウンロードする・つないだ動画を作るノード |
| `custom_nodes/katachi_ps_first_image/` | 最初の画像をアップロードして、動画の大きさを決めるノード |

言葉の意味：**最初の画像**＝動画1本目の0秒目になる1枚。**人物の画像**＝同じ人物の顔5枚（正面・左45度・右45度・左の真横・右の真横）。**RefMod**＝人物の画像から作るファイルで、動画で顔を保つために使います。**素材箱**＝作った1本1本（動画と、続きを作るためのファイル）の置き場所。

- 初期設定：1本 124 フレーム（約5秒）×4本、引き継ぎ 22 フレーム（約0.9秒）、動画の大きさは最初の画像の縦横比から約0.4MP（縦長でおよそ 480×864）。
- 一言の欄は空です。動画で使った一言は動画の中で紹介しています。

## 必要なもの

- **ComfyUI**：v0.44 以上（10Eros Max v1.0 を読むのに必要）。動画では v0.45.2 を使っています。
- **GPU**：動画では Google Colab の A100（80GB）で動かしています。家庭用 GPU では試していません。
- **ffmpeg**：つないだ動画を作るときに使います。
- **カスタムノード**（ComfyUI/custom_nodes/ に入れます。動画で使った版のコミットも書いておきます）

| ノード | 使うワークフロー | ライセンス |
|---|---|---|
| [ComfyUI-MiniMaxH3-PrefixStream](https://github.com/knoic/ComfyUI-MiniMaxH3-PrefixStream)（`e5dc4cd`） | 動画 A・B、つなぐ | MIT |
| [ComfyUI-MiniMaxH3Mod](https://github.com/Luisacaotica/ComfyUI-MiniMaxH3Mod)（RefMod、`f946208`） | 動画 A・B、RefMod 作り | MIT |
| [MiniMax-H3-Prompt-Rewriter-ComfyUI](https://github.com/pytraveler/MiniMax-H3-Prompt-Rewriter-ComfyUI)（v0.27.1、`14c0712`） | プロンプト作り | MIT |
| このフォルダの `custom_nodes/` の3つ | 全体 | MIT |

## モデル

ファイル名のリンクから直接ダウンロードできます（動画で使った版に固定したリンクです）。片方のモデルだけで作るときは、使わない方の本体モデルは要りません。

| ファイル | 置き場所（ComfyUI/models/ の中） | 大きさ | 使うワークフロー |
|---|---|---|---|
| [10Eros_Max_8stepTurbo_v1.0_hybrid-int8_HQ.safetensors](https://huggingface.co/TenStrip/10Eros-Max/resolve/875036a9e9c363483095c82ee5da18fee3cef08b/10Eros_Max_8stepTurbo_v1.0_hybrid-int8_HQ.safetensors) | `diffusion_models` | 約22.9GB | 動画 A |
| [Minimax-H3-Sulphur3-10Erosmax-Merge_int8_convrot.safetensors](https://huggingface.co/OliviaRossi/Minimax-H3-Sulphur3-10Erosmax-Merge/resolve/92989bd86874f6c7793d9bbad834b73dd4592918/Minimax-H3-Sulphur3-10Erosmax-Merge_int8_convrot.safetensors) | `diffusion_models` | 約21.1GB | 動画 B |
| [qwen3vl_32b_minimax_h3_int8_convrot.safetensors](https://huggingface.co/Comfy-Org/MiniMax-H3/resolve/4cc1d817b6184899b41293954329f576cb5ae86b/text_encoders/qwen3vl_32b_minimax_h3_int8_convrot.safetensors) | `text_encoders` | 約27.1GB | 動画 A・B |
| [minimax_h3_video_vae_fp16.safetensors](https://huggingface.co/Comfy-Org/MiniMax-H3/resolve/4cc1d817b6184899b41293954329f576cb5ae86b/vae/minimax_h3_video_vae_fp16.safetensors) | `vae` | 約5.2GB | 動画 A・B、RefMod 作り |
| [minimax_h3_audio_vae_fp32.safetensors](https://huggingface.co/Comfy-Org/MiniMax-H3/resolve/4cc1d817b6184899b41293954329f576cb5ae86b/vae/minimax_h3_audio_vae_fp32.safetensors) | `vae` | 約0.6GB | 動画 A・B |

合計 約77GB です。プロンプト作りの LLM（[Qwen3.5-9B Uncensored（HauhauCS）](https://huggingface.co/HauhauCS/Qwen3.5-9B-Uncensored-HauhauCS-Aggressive) の Q4_K_M、約6.5GB）は、プロンプト作りのノードが初回に `models/LLM/` へ自動で取得します。

| モデル | ライセンス |
|---|---|
| MiniMax H3・10Eros Max v1.0・10Eros Max ＋ Sulphur-3（マージ） | MiniMax H3 Community License（10Eros Max は LTX 2.3・Wan 2.2・Krea 2 のライセンスもかかります。マージは上の「ライセンスについて」を見てください） |
| Qwen3.5-9B Uncensored（HauhauCS） | Apache-2.0（モデルページの表記） |

## プロンプト作りの準備

動画では、画像の説明にも書き手と同じ LLM（Qwen3.5-9B Uncensored）を使っています。プロンプト作りのノードの一覧では、このモデルは書き手にしか入っていないので、画像の説明の一覧に1行足します。

1. ComfyUI を一度起動すると、`ComfyUI/user/minimax_h3_rewriter/models.json` ができます
2. その中の `"captioners": [ … ]` の最後に、次の1つを足して保存し、ComfyUI を起動し直します

```json
{
  "name": "Qwen3.5-9B Uncensored (HauhauCS)",
  "repo": "HauhauCS/Qwen3.5-9B-Uncensored-HauhauCS-Aggressive",
  "file": "Qwen3.5-9B-Uncensored-HauhauCS-Aggressive-Q4_K_M.gguf",
  "mmproj": "mmproj-Qwen3.5-9B-Uncensored-HauhauCS-Aggressive-BF16.gguf",
  "format": "gguf",
  "download_gb": 6.5,
  "vram": "~8 GB",
  "note": "same GGUF as the writer, plus its vision projector"
}
```

- Qwen3.5 は何も言わないと答える前に長く考え、画像の説明の文字数を使い切ってしまうことがあります。動画では、ComfyUI を起動する前に環境変数 `LLAMA_ARG_REASONING=off` を入れています。
- LLM を動かす llama.cpp は、ノードが初回に CPU 版を自動で取得します（遅い）。動画では、llama.cpp（`b10310`）を CUDA で組み立てて、その場所を `ComfyUI/user/minimax_h3_rewriter/llama_bin.txt` に書いています。

## 使い方

1. このページ上のファイル一覧から JSON ファイルを開き、右上のダウンロードボタン（Download raw file）で保存します。`custom_nodes/` の3つのフォルダは、中のファイルを同じ形で ComfyUI/custom_nodes/ に置き、ComfyUI を起動し直します
2. **RefMod を作る**：人物の画像（同じ人物の顔5枚）を ComfyUI の `input/katachi_character/` に入れ、`9_RefMod作り.json` を開いて「実行する」を押します。`models/refmods/` に `person` という名前の RefMod ができます
3. **最初の画像とプロンプト**：`4clips_1_プロンプト作り.json` を開き、紫の「最初の画像（ここでアップロード）」で画像をアップロードします。オレンジ色の **★クリップNの一言** に、そのクリップで起きることを日本語で書いて「実行する」を押すと、右の「クリップNのプロンプト（できあがり）」に英文のプロンプトが出ます
4. **動画 A**：`4clips_2A_動画_v1.0.json` を開き、その文章をオレンジ色の **★クリップNのプロンプト（ここに貼る）** に同じ番号どうしで貼って、「実行する」を4回押します（1回で1本。2回目からは続きの1本）
5. **動画 B**：`4clips_2B_動画_マージ.json` にも**同じ文章**を貼り、A と同じ回数「実行する」を押します
6. **つなぐ**：`7A_…`・`7B_…` をそれぞれ開いて「実行する」を押すと、つないだ動画ができます

- A と B を交互に作ると、そのたびに本体モデルを読み直すので時間がかかります。A を最後まで作ってから B がおすすめです。
- 各ワークフローの左上のメモに、作り直し方や、別の画像で次の動画を作るときの手順を書いています。
- できた1本1本は `output/minimax_h3_bins/` の素材箱（A は `compare_a`、B は `compare_b`）に、つないだ動画は `output/h3ps_joined/` に入ります。

## Colab ですぐ動かしたい方へ

このワークフローを Colab ですぐ動かせるノートブックと、詳しい手順書は、BOOTH のショップ「AIカタチラボ」で扱っています。

→ [AIカタチラボ（BOOTH）](https://aikatachilabo.booth.pm/)

## 注意

- 動画の中で動作を確認したノートブックから、ワークフローの部分を取り出したものです。
- 実在の人物に似せた画像・動画、未成年に見える人物、同意のない内容は作らないでください。
- 無保証です。使ったことで生じた損害について責任は負いません。
- このワークフローは、モデル・ノードを配布元から取得して動かします。配布元が公開をやめたり、ファイルを消したり、内容を変えたりした場合は、その部分が動かなくなることがあります。これによる不具合や損害について、責任は負いません。
- 個別の使い方サポートや、ComfyUI・ノード・モデルの更新への対応はお約束できません。

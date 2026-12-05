# Irodori-TTS の声で MiniMax H3 の口を合わせるワークフロー（テキスト → 画像 → 声 → 動画 → 高解像度）

YouTube「AIカタチラボ」の動画で使った [ComfyUI](https://github.com/Comfy-Org/ComfyUI) のワークフローです。テキストから人物・服・背景の画像を作り、日本語の声を [Irodori-TTS](https://huggingface.co/Aratako/Irodori-TTS-v4.1-Small) で作って、その声のまま人物が話して動く長い動画（4本をつないだもの）にし、高解像度まで1本のワークフローで進めます。

- 動画：https://youtu.be/xMKK7tWum6E

同じ動かす画像・同じプロンプトから、声の入れ方だけを変えた2つの動画を作れます。

| | A | C |
|---|---|---|
| 声 | 入れない（H3 が声も作る） | ②-2 で選んだ Irodori-TTS の声を、そのまま動画の音にする |
| H3 が作るもの | 映像と声 | 映像（口の動き）だけ |
| 共通 | 動かす画像・人物の手本（RefMod）・プロンプト・seed・4本の長さ・PrefixStream | ← 同じ |

> **このフォルダに入れたのは、動画の中で最後まで動かして確かめた工程（① 〜 ⑥）だけです。** 動画の撮影時に試した顔を直す工程（FaceRefine）は、最後まで確かめられなかったので入れていません。

> **ライセンスについて（必ずお読みください）**
> 動画のモデルは [MiniMax H3 Community License](https://huggingface.co/MiniMaxAI/MiniMax-H3/blob/main/LICENSE)、画像のモデルは [MiniMax-H3-Image Community License](https://huggingface.co/MiniMaxAI/MiniMax-H3-Image/blob/main/LICENSE) にしたがって配布されています。米国・EU・英国・韓国は対象の地域から外れています。作ったものを公開するときは AI で作ったことを明示してください。年商や地域によって条件が変わるので、使う前にライセンス本文と各配布元のページを確認してください。
> Irodori-TTS は MIT ですが、配布元は同意のない声の複製・なりすまし・誤情報への使用を禁止しています。
> ⑥ の h3upscale LoRA のライセンスは、はっきりしません。配布元は「学習データ（[Alissonerdx/h3upscale-4k](https://huggingface.co/datasets/Alissonerdx/h3upscale-4k)）と MiniMax H3 の条件を読んでから、再配布・商用に使うこと」としています。学習データのライセンスは「other」で、条件はページに書かれていません。
> このフォルダのワークフロー（JSON）と `custom_nodes/` の3つのノードは MIT ライセンスですが、モデルとほかのカスタムノードにはそれぞれのライセンスが別にかかります。

## 入っているもの

| ファイル | 中身 |
|---|---|
| `H3_Talk_話す.json` | ワークフロー本体（① 〜 ⑥ の区画）。区画ごとにオン／オフして上から順に進めます |
| `custom_nodes/h3flow/` | 区画どうしをファイルでつなぐノード（画像の保存と番号選び・人物の手本・服と背景・プロンプト拡張の切り替え） |
| `custom_nodes/h3talk/` | 声づくり（候補3つから選ぶ）・次の1本の段取り・声の固定と付け直し・A/C ごとにつなぐノード。`config.json` は4本（カット・カット・カット・続き）・引き継ぎ 39 フレームの設定です |
| `custom_nodes/h3ps_tools/` | 何本目かでプロンプトを切り替える・1本をダウンロードする・つないだ動画を作るノード |

| 順 | 区画 | 入れるもの | 出てくるもの |
|---|---|---|---|
| 1 | ① T2I | テキスト（人物の顔） | 画像4枚 → 番号で1枚選ぶ |
| 2 | ①-2 服・背景づくり | テキスト（服・場所） | 服・背景の画像（各2枚 → 番号で1枚ずつ選ぶ） |
| 3 | ②-1 手本づくり | ① で選んだ画像 | 人物の手本5枚＋ RefMod（自動） |
| 4 | ②-2 声づくり | セリフ＋声の説明文 | 声の候補3つ → 番号で1つ選ぶ（1本ずつ。2本目からは1本目の声が手本） |
| 5 | ②-3 動かす画像づくり | 人物の手本＋服・背景＋テキスト | 動かす画像（2枚 → 番号で1枚選ぶ。カットの本の数だけ作る） |
| 6 | ③ I2V ＋ ④ 長尺 | 動かす画像＋RefMod＋テキスト＋選んだ声 | 動画1本（長さは声に合わせて自動）。A と C を切り替え |
| 7 | ⑤ つなぐ | A か C の 1〜4本目 | つないだ動画 |
| 8 | ⑥ 高解像度に | つないだ動画（A・C それぞれ） | 約2倍の大きさの動画（約1088×1920） |

言葉の意味：**人物の手本**＝同じ人の顔の画像5枚（正面・斜め左・斜め右・横左・横右）。**RefMod**＝人物の手本から作るファイルで、動画で顔を保つために使います。**動かす画像**＝動画の0秒目になる1枚。**カット／続き**＝カットは新しい動かす画像から作る本、続きは前の本の最後 1.6 秒を引き継いで作る本（PrefixStream）。**素材箱**＝作った1本1本（動画と、続きを作るためのファイル）の置き場所。

- テキストの欄（オレンジ色の ★）は空です。動画で使ったテキストは動画の中で紹介しています。
- 画像は 1536×2688、動画は 768×1344（9:16）。1本の長さは選んだ声の長さから自動で決まります。

## 必要なもの

- **ComfyUI**：動画では v0.45.2 を使っています。
- **GPU**：動画では Google Colab の A100（80GB）で動かしています。家庭用 GPU では試していません。
- **ffmpeg**：つないだ動画を作るときに使います。
- **カスタムノード**（ComfyUI/custom_nodes/ に入れます。動画で使った版のコミットも書いておきます）

| ノード | 使う区画 | ライセンス |
|---|---|---|
| [ComfyUI-MiniMaxH3Mod](https://github.com/Luisacaotica/ComfyUI-MiniMaxH3Mod)（RefMod、`f946208`） | ②-1・③④ | MIT |
| [ComfyUI-MiniMaxH3-PrefixStream](https://github.com/knoic/ComfyUI-MiniMaxH3-PrefixStream)（`e5dc4cd`） | ③④・⑤ | MIT |
| [ComfyUI-IrodoriTTS](https://github.com/hybskgks28275/ComfyUI-IrodoriTTS)（`4c1ce4f`。README どおりに requirements.txt も入れます） | ②-2 | MIT |
| [ComfyUI-H3-Video-Upsampler](https://github.com/dntpi/ComfyUI-H3-Video-Upsampler)（`36cb612`） | ⑥ | MIT |
| このフォルダの `custom_nodes/` の3つ | 全体 | MIT |

## モデル

ファイル名のリンクから直接ダウンロードできます（動画で使った版に固定したリンクです）。

| ファイル | 置き場所（ComfyUI/models/ の中） | 大きさ | 使う区画 |
|---|---|---|---|
| [minimax_h3_image_pruned_int8_convrot.safetensors](https://huggingface.co/Comfy-Org/MiniMax-H3-Image/resolve/0bb149f51e3156ed4b90dd45d5620346bfe1df8f/diffusion_models/minimax_h3_image_pruned_int8_convrot.safetensors) | `diffusion_models` | 約21.0GB | ①・①-2・②-1・②-3 |
| [minimax_h3_image_vae_fp16.safetensors](https://huggingface.co/Comfy-Org/MiniMax-H3-Image/resolve/0bb149f51e3156ed4b90dd45d5620346bfe1df8f/vae/minimax_h3_image_vae_fp16.safetensors) | `vae` | 約1.2GB | ①・①-2・②-1・②-3 |
| [qwen3.5_9b_w4a8_gptq.safetensors](https://huggingface.co/Comfy-Org/Qwen3.5/resolve/a3f61d217d07c6936174625ce5d06e6079e9393e/text_encoders/qwen3.5_9b_w4a8_gptq.safetensors) | `text_encoders` | 約7.3GB | ① のプロンプト拡張 |
| [qwen3vl_32b_minimax_h3_int8_convrot.safetensors](https://huggingface.co/Comfy-Org/MiniMax-H3/resolve/4cc1d817b6184899b41293954329f576cb5ae86b/text_encoders/qwen3vl_32b_minimax_h3_int8_convrot.safetensors) | `text_encoders` | 約27.1GB | 画像と動画で共通 |
| [minimax_h3_hybrid_fl2va_ref2va_b25-49-int8.safetensors](https://huggingface.co/smhfacct/Minimax-H3-fl2va-ref2va-hybrid-models/resolve/a36feb17fbd1f20ff4bdd509ccd07e2b7b585a38/minimax_h3_hybrid_fl2va_ref2va_b25-49-int8.safetensors) | `diffusion_models` | 約21.0GB | ③④ |
| [pika_h3_flex_fl2va_comfy_bf16.safetensors](https://huggingface.co/Pika-Labs/Pika-H3-Flex/resolve/ca45d99f9b1d1859ffb9dc1cd6bfaaa994257f56/comfy/loras/pika_h3_flex_fl2va_comfy_bf16.safetensors) | `loras` | 約2.0GB | ③④ |
| [minimax_h3_video_vae_int8_convrot.safetensors](https://huggingface.co/Comfy-Org/MiniMax-H3/resolve/4b53a35191437de05370da548e59aeabe2a5a09a/vae/minimax_h3_video_vae_int8_convrot.safetensors) | `vae` | 約2.8GB | ③④・⑥ |
| [minimax_h3_audio_vae_fp32.safetensors](https://huggingface.co/Comfy-Org/MiniMax-H3/resolve/4cc1d817b6184899b41293954329f576cb5ae86b/vae/minimax_h3_audio_vae_fp32.safetensors) | `vae` | 約0.6GB | ③④・⑥ |
| [minimax_h3_ref2va_pruned_int8_convrot.safetensors](https://huggingface.co/Comfy-Org/MiniMax-H3/resolve/4cc1d817b6184899b41293954329f576cb5ae86b/diffusion_models/minimax_h3_ref2va_pruned_int8_convrot.safetensors) | `diffusion_models` | 約21.0GB | ⑥ |
| [minimax_h3_latent_upscaler_3d_conv_v1_bf16.safetensors](https://huggingface.co/LBH-123-AI/Minimax_h3_latent_Upscaler/resolve/3f941d5d182014dd5c0a5e16330420ee2d4aa0c6/minimax_h3_latent_upscaler_3d_conv_v1/minimax_h3_latent_upscaler_3d_conv_v1_bf16.safetensors) | `latent_upscale_models`（名前を **minimax_h3_latent_upscaler_3d_bf16.safetensors** に変えて置きます） | 約0.7GB | ⑥ |
| [h3upscale_v2_x2.safetensors](https://huggingface.co/sandpies/ComfyUI-H3-Video-Upsampler/resolve/9337fe00d0753d249aba6181b81d3b6a62bccb52/lora/h3upscale_v2_x2.safetensors) | `loras` | 約0.6GB | ⑥ |

合計 約105GB です。声づくりの [Irodori-TTS v4.1-Small](https://huggingface.co/Aratako/Irodori-TTS-v4.1-Small)（`2b28324`）と音声コーデック [Semantic-DACVAE-Japanese-32dim](https://huggingface.co/Aratako/Semantic-DACVAE-Japanese-32dim)（`47376ee`）、約3.5GB は、ComfyUI-IrodoriTTS が `models/irodori_tts/` に版を固定して取得します。

| モデル | ライセンス |
|---|---|
| MiniMax H3（テキストエンコーダー・VAE・ref2va）・ハイブリッド版（smhfacct、元の H3 の条件を引き継ぐ）・Pika-H3-Flex | MiniMax H3 Community License |
| MiniMax-H3-Image | MiniMax-H3-Image Community License |
| Qwen3.5 9B（プロンプト拡張）・潜在アップスケーラー（LBH-123-AI） | Apache-2.0 |
| Irodori-TTS v4.1-Small・Semantic-DACVAE-Japanese-32dim | MIT |
| h3upscale LoRA（sandpies） | はっきりしません（上の「ライセンスについて」を見てください） |

## 使い方

1. このページ上のファイル一覧から `H3_Talk_話す.json` を開き、右上のダウンロードボタン（Download raw file）で保存します。`custom_nodes/` の3つのフォルダは、中のファイルを同じ形で ComfyUI/custom_nodes/ に置き、ComfyUI を起動し直します
2. ワークフローを開くと **① T2I** だけがオンです。区画は名前の帯をクリックして選び **Ctrl+B** でオン／オフします（紫＝オフ）。オンにする区画は1つずつです。どの区画にも、左上に使い方のメモがあります
3. **人物と素材を決める**：① で人物の見た目を書いて「実行する」→ 4枚から選ぶ。①-2 で服・背景を作る。②-1 で ① の画像の番号を入れて「実行する」→ 人物の手本5枚（`input/h3flow_character/`）と RefMod が自動でできます
4. **声を作る**：②-2 の ★セリフ1〜4 と ★声の説明文 を書き、clip を1本目にして「実行する」→ 候補3つから番号で選んで、もう一度「実行する」。2本目〜4本目も同じようにします
5. **動かす画像を作る**：②-3 で、カットの本（1〜3本目）ごとに1枚ずつ作ります
6. **動画を作る**：③④ の「次の1本」の voice_mode を **C** にし、動かす画像の番号と ★クリップ1〜4のプロンプト を入れて、「実行する」を4回押します（1回で1本）。続けて voice_mode を **A** にして、同じように4回押します
7. **つなぐ・高解像度に**：⑤ で voice_mode を A にして「実行する」→ ⑥ で「実行する」。次に ⑤ を C にして「実行する」→ ⑥ で「実行する」。⑥ の動画（`output/h3flow_finish/Upsampled/` の `talk_A_upsampled_…`・`talk_C_upsampled_…`）が完成です

- 作り直したい1本があるときは、③④ の「次の1本」の make で「N本目を作り直す」を選んで「実行する」。終わったら「自動（次の1本）」に戻します。
- できた1本1本は `output/minimax_h3_bins/talk/` の素材箱に、つないだ動画は `output/h3ps_joined/` に入ります。

## Colab ですぐ動かしたい方へ

このワークフローを Colab ですぐ動かせるノートブックと、詳しい手順書は、BOOTH のショップ「AIカタチラボ」で扱っています。

→ [AIカタチラボ（BOOTH）](https://aikatachilabo.booth.pm/)

## 注意

- 動画の中で動作を確認したノートブックから、ワークフローの部分を取り出したものです。
- 実在の人物に似せた画像・動画・声、未成年に見える人物、同意のない内容は作らないでください。
- 無保証です。使ったことで生じた損害について責任は負いません。
- このワークフローは、モデル・LoRA・ノードを配布元から取得して動かします。配布元が公開をやめたり、ファイルを消したり、内容を変えたりした場合は、その部分が動かなくなることがあります。これによる不具合や損害について、責任は負いません。
- 個別の使い方サポートや、ComfyUI・ノード・モデルの更新への対応はお約束できません。

# AIカタチラボ ワークフロー集

YouTube「AIカタチラボ」の動画で使った、[ComfyUI](https://github.com/comfyanonymous/ComfyUI) のワークフローと Colab ノートブックを無料で公開しています。動画ごとにフォルダを分けています。フォルダ名の先頭の3桁は動画の番号で、操作手順動画のタイトルの末尾にある「No.」の番号と同じです。使い方は各フォルダの README を見てください。

## フォルダ一覧

| フォルダ | 中身 | 主に使うモデル | 動画 | 操作手順 |
|---|---|---|---|---|
| [001_H3_I2V](001_H3_I2V) | 画像から音声つきの動画を作るワークフロー（I2V / L2V / FL2V） | MiniMax H3 | [1本目](https://youtu.be/Qqm-3XHxuH4) | ー |
| [001_10Eros_Realism_Anime](001_10Eros_Realism_Anime) | 10Eros Max で動画を作るワークフロー（実写版・アニメ版） | MiniMax H3（10Eros Max） | [1本目](https://youtu.be/Qqm-3XHxuH4) | ー |
| [002_10Eros_Turbo](002_10Eros_Turbo) | 高速化が入ったモデルで、7ステップほどで動画を作るワークフロー（I2V / T2V） | MiniMax H3（10Eros Max TURBO-hybrid） | [2本目](https://youtu.be/xrwEXFcKt_k) | ー |
| [004_ForgeNeo](004_ForgeNeo) | Forge Neo を Google Colab で起動するノートブック（Anima 入り） | Anima 系（初期設定は anima-aesthetic-v1.1） | [4本目](https://youtu.be/_0a4ULyLpAQ) | ー |
| [005_QwenImage21](005_QwenImage21) | 画像生成・画像編集・複数画像合成のワークフロー | Qwen-Image 2.1 | [5本目](https://youtu.be/bWXlMPHS9n0) | ー |
| [006_H3_Extender_RefMod](006_H3_Extender_RefMod) | クリップをつないで長い動画にし、最後まで同じ顔を保つワークフロー | MiniMax H3（10Eros Max） | [6本目](https://youtu.be/oiusJ_s7w7M) | [操作の流れ](https://youtu.be/x5J0mkZXqO0) |
| [008_H3_Finish](008_H3_Finish) | 作った動画の顔を直し、全体を高解像度にするワークフロー（顔を直す 実写・アニメ／全体を高解像度に） | MiniMax H3（10Eros Max ほか） | [8本目](https://youtu.be/mVo6Vim0Gpg) | [操作の流れ](https://youtu.be/UDHmOBbeOz0) |
| [009_MOSS_Image](009_MOSS_Image) | 枠を描いて人や物・文字（英語・日本語）の配置を決め、画像を作るワークフロー | MOSS-Image | [9本目](https://youtu.be/6GA2ObAW-cs) | [操作の流れ](https://youtu.be/aRB1fupTueo) |
| [010_H3_PrefixStream](010_H3_PrefixStream) | 前の1本の終わりを引き継いで、つなぎ目がなめらかな長い動画を作り、最後まで同じ顔を保つワークフロー（PrefixStream × RefMod） | MiniMax H3（10Eros Max） | [10本目](https://youtu.be/DyX4Btu6ozk) | [操作の流れ](https://youtu.be/ZRbg2pmQw9M) |
| [011_P-H3-Image_NoLoRA](011_P-H3-Image_NoLoRA) | LoRA を作らずに、人物の顔・服・ポーズの画像から、同じ人物のまま服やポーズを変えた画像を作るワークフロー（画像1〜5枚） | P-H3-Image | [11本目](https://youtu.be/pgHUkuruoyE) | [操作の流れ](https://youtu.be/orWu-1j3C0A) |
| [012_MiniMax-H3_Text2Image2Video](012_MiniMax-H3_Text2Image2Video) | テキストから人物・服・背景の画像を作り、その人物が話して動く長い動画にして、高解像度・顔の仕上げまで1本で進めるワークフロー | MiniMax-H3-Image ＋ MiniMax H3 | [12本目](https://youtu.be/gI7Rubcn18E) | [操作の流れ](https://youtu.be/01JJd8gWt04) |
| [013_10ErosMax-v1_vs_Sulphur3-Merge](013_10ErosMax-v1_vs_Sulphur3-Merge) | 同じ画像・同じプロンプトで、2つのモデル（10Eros Max v1.0 と、10Eros Max ＋ Sulphur-3 のマージ）の長い動画を作り、見比べるワークフロー（PrefixStream × RefMod） | MiniMax H3（10Eros Max v1.0／マージ） | [13本目](https://youtu.be/z9lxkrpA_Ys) | [操作の流れ](https://youtu.be/DBTdCxMm2mk) |
| [014_Irodori-TTS_MiniMax-H3_LipSync](014_Irodori-TTS_MiniMax-H3_LipSync) | テキストから人物・服・背景の画像を作り、Irodori-TTS で作った日本語の声に口を合わせて、その人物が話して動く長い動画にし、高解像度まで1本で進めるワークフロー（声の入れ方 A・C を比べられます） | MiniMax-H3-Image ＋ MiniMax H3 ＋ Irodori-TTS | [14本目](https://youtu.be/xMKK7tWum6E) | [操作の流れ](https://youtu.be/jq758MA_ktc) |

## モデルのライセンス

モデルはこのリポジトリに入っていません。各フォルダの README にある配布元から取得し、それぞれのライセンスにしたがって使ってください。

- **MiniMax-H3-Image**（012・014）：[MiniMax-H3-Image Community License](https://huggingface.co/MiniMaxAI/MiniMax-H3-Image/blob/main/LICENSE)。MiniMax H3 とは別のライセンスです。米国・EU・英国・韓国での利用と、作った画像・動画をそれらの地域で表示することが認められていません。世界から見られる場所に公開する前に、MiniMax の許可（waiver）の申請先 https://platform.minimax.io/console/license を確認してください。
- **MiniMax H3 とその派生モデル（10Eros Max・P-H3-Image・013 のマージなど）**：[MiniMax H3 Community License](https://huggingface.co/MiniMaxAI/MiniMax-H3/blob/main/LICENSE)。生成した動画・画像を公開するときは AI で作ったことを明示し、商用で使う場合は「MiniMax H3」の表示が必要です。地域や事業の規模によって条件が変わるので、使う前にライセンス本文を確認してください。
- **Anima**（004）：[CircleStone Labs Non-Commercial License](https://huggingface.co/circlestone-labs/Anima/blob/main/LICENSE.md)。非商用ライセンスです。
- **Qwen-Image 2.1**（005）：[Qwen RESEARCH LICENSE](https://huggingface.co/Qwen/Qwen-Image-2.1/blob/main/LICENSE)。研究・評価のみで、商用利用はできません。
- **InsightFace buffalo_l**（008・012 の実写の顔の見分けに使用、ノードが自動で取得）：非商用の研究用です。
- **Irodori-TTS**（014）：MIT。配布元は、同意のない声の複製・なりすまし・誤情報への使用を禁止しています。

## このリポジトリのライセンス

このリポジトリのファイルは [MIT License](LICENSE) です。ほかの方のワークフローを元にしたものは、各フォルダの README に元にしたものとその著作権表示を書いています。カスタムノードや ComfyUI 本体は入っていないので、それぞれの配布元から入れてください。

## 注意

- どれも、動画の中で動作を確認したものを共有しています。
- 無保証です。使ったことで生じた損害について責任は負いません。
- 個別の使い方サポートや、ComfyUI・ノード・モデルの更新への対応はお約束できません。

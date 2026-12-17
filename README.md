# Evil Genius 日本語化パッチ v3.0.0

初代『Evil Genius』Steam 英語版用の非公式ファン翻訳です。第3版からゲームフォルダーに追加するだけで使えます。

[パッチ ZIP](https://github.com/zarame0141/evil-genius-jp/releases/download/v3.0.0/Evil-Genius-JP-3.zip) ／ [スクリーンショットと導入手順](https://zarame0141.github.io/evil-genius-jp/#screenshots) ／ [取り外し方・注意事項](README.txt)

## 導入

1. ゲームを終了し、Steam の言語設定を English にします。
2. ZIP を展開し、DynamicResources と EvilGeniusJP を EvilGeniusLauncher.exe と同じ場所にコピーします。既存のフォルダーに追加します。同名ファイルがある場合は上書きせず、先に退避してください。
3. Steam から通常どおり起動します。旧版の専用ランチャーや別途フォントの導入は不要です。

メニュー、目標、悪事、研究、用語集などを翻訳しました。画像や動画内の英語、音声はそのままです。一部に機械翻訳を含みます。Windows の英語版コピーで起動、最初の目標、用語集を確認しました。全編や他の MOD との互換性は未確認です。

## 開発者向け

[ja.json](ja.json) に UTF-8 で訳文を収録しています。[build.py](build.py) は手元の原作の版を照合し、翻訳した表示用ファイルを出力します。[font.ps1](font.ps1) で Noto Sans JP から描画した独自ビットマップフォントを使います。[SIL OFL 1.1](OFL.txt) を参照してください。

ZIP を再生成する場合のみ Windows、Python 3.10 以降、PowerShell 7、Noto Sans JP と未改造のゲームが必要です。作業用コピーで下記を実行すると docs 内の ZIP とチェックサムを更新します。

~~~powershell
py build.py "C:\Program Files (x86)\Steam\steamapps\common\Evil Genius"
~~~

ゲームの権利は各権利者に帰属します。

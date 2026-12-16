# Evil Genius 日本語化パッチ

Steam 英語版の初代『Evil Genius』用の非公式日本語化パッチです。第2版では用語集全222ファイルを見直し、209ファイルの訳文を修正しました。

[紹介・導入ガイド](https://zarame0141.github.io/evil-genius-jp/) ／ [パッチのダウンロード](https://github.com/zarame0141/evil-genius-jp/releases/download/v2.1.0/Evil-Genius-JP-2.zip) ／ [動作確認の範囲と注意事項](README.txt)

## 導入

Windows、Python 3.10 以降、PowerShell 7、Noto Sans JP、インストール済みの Steam 英語版が必要です。

1. ゲームを終了し、パッチの ZIP をゲームの外にある書き込み可能な専用フォルダーに展開します。
2. 展開先でターミナルを開き、下記のパスを実際のインストール先に合わせて実行します。
3. 生成後に Play-JP.cmd を実行します。Steam からは引き続き英語版が起動します。

~~~powershell
py build.py "C:\Program Files (x86)\Steam\steamapps\common\Evil Genius"
~~~

## ソース構成

- [build.py](build.py) は元データのハッシュを照合し、訳文とフォントを適用したゲームのコピーを作成します。
- [font.ps1](font.ps1) はインストール済みの Noto Sans JP から字形を生成します。
- [ja.json](ja.json) に UTF-8 の訳文を収録しています。編集時は識別子や変数、XML上の位置を維持してください。
- [Play-JP.cmd](Play-JP.cmd) は生成したコピーの起動用です。
- [docs](docs) は GitHub Pages の公開ファイルです。

本パッチは非公式です。原作の権利は各権利者に帰属します。原作のプログラムや画像、フォント本体は含みません。生成したゲームのコピーは再配布しないでください。

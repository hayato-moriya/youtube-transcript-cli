# YouTube字幕取得CLI

YouTube URLから字幕を取得し、テキストとセグメントJSONとして保存する最小構成のCLIツールです。公開動画を対象に、`youtube-transcript-api` を使って日本語字幕を優先し、なければ英語字幕を試します。手動字幕と自動生成字幕の両方を対象にします。

## セットアップ方法

1. Python 3.11 を用意します。
2. 仮想環境を作成して有効化します。

```bash
python3.11 -m venv .venv
source .venv/bin/activate
```

3. 依存関係をインストールします。

```bash
pip install -r requirements.txt
```

## 実行方法

通常URL:

```bash
python app.py "https://www.youtube.com/watch?v=XXXXXXXXXXX"
```

短縮URL:

```bash
python app.py "https://youtu.be/XXXXXXXXXXX"
```

Shorts URL:

```bash
python app.py "https://www.youtube.com/shorts/XXXXXXXXXXX"
```

成功すると次を行います。

- コンソールに字幕の冒頭200文字を表示
- `transcript.txt` に全文を保存
- `segments.json` に `start` / `duration` / `text` を含む配列を保存

失敗した場合は、原因に応じたメッセージを表示して終了コード `1` で終了します。

## できること

- `watch` / `youtu.be` / `shorts` 形式のURLから `video_id` を抽出する
- 優先言語 `["ja", "en"]` で字幕取得を試す
- 手動字幕があれば優先し、なければ自動生成字幕を試す
- 字幕結果をテキストとJSONの両方で保存する

## できないこと

- 非公開動画、削除済み動画、地域制限のある動画への対応
- ログインが必要な動画への対応
- YouTube側に字幕が存在しない動画からの字幕取得
- 翻訳字幕の生成や話者分離などの高度な整形

## よくある失敗例

- `URLエラー`: YouTube以外のURL、または `video_id` が壊れているURLです
- `字幕なし`: 字幕そのものが無効、未公開、または `ja` / `en` に存在しません
- `字幕取得失敗`: 動画が利用不可、あるいは取得時に通信やサービス側の問題が起きています
- `ライブラリ例外`: 想定外の例外です。依存関係の再インストールやURLの再確認を試してください

## テスト

`video_id` 抽出の単体テストを実行できます。

```bash
python -m unittest discover -s tests
```

## 手動確認の手順

READMEに沿った手動確認は次の順で進めると分かりやすいです。

1. 仮想環境を作成して有効化します。
2. `pip install -r requirements.txt` を実行します。
3. 字幕のある公開動画URLで `python app.py "<YouTube URL>"` を実行します。
4. コンソールに `video_id` と字幕プレビューが表示されることを確認します。
5. `transcript.txt` と `segments.json` が生成されることを確認します。
6. 字幕のない動画や不正URLでも実行し、分かりやすいエラーメッセージと終了コード `1` を確認します。

## 改善候補

1. `--output-dir` や `--lang` オプションを追加して保存先と言語優先順位を切り替えられるようにする
2. `srt` / `vtt` 形式でも書き出せるようにして動画編集や要約フローに流し込みやすくする
3. 複数URLの一括処理や再試行処理を追加して、実運用で使いやすくする

# Pythonにおける UTF-8 と UTF-8-SIG の違い

## 1. 概要

PythonでJSON設定ファイルを読み込む際、`encoding="utf-8"` と `encoding="utf-8-sig"` のどちらを指定するべきかを整理する。

通常のUTF-8（BOMなし）で保存されたファイルであれば、どちらでも正常に読み込める。ただし、BOM付きのファイルにも対応するためには、`utf-8-sig` が便利である。

## 2. BOMとは

BOMは Byte Order Mark の略である。UTF-8ではファイル先頭に次の3バイトが付加されることがある。

``` text
EF BB BF
```

UTF-8はバイト順を判別する必要がないため、BOMは必須ではない。主に文字コードを識別する目印として利用される。`utf-8-sig` の sig は signature（署名）の略である。

例えば、`{"ip": "192.168.1.1"}` というJSONの先頭部分は次のようになる。

``` text
BOMなし:           7B 22 69 70 22 3A ...
BOMあり: EF BB BF  7B 22 69 70 22 3A ...
         └─ BOM ─┘
```

BOMの有無によって、日本語などの本文の文字コードが変わるわけではない。

## 3. 読み込み時の違い

  ファイル形式       utf-8                 utf-8-sig
  ------------------ --------------------- -----------------------
  UTF-8（BOMなし）   正常                  正常
  UTF-8（BOMあり）   BOMが文字として残る   BOMを除去して読み込む

`utf-8` でもBOM付きファイルをテキストとして読み込むこと自体は可能である。ただし、先頭に `\ufeff` という文字が残る。

この文字を含む文字列を `json.load()` や `json.loads()` で解析すると、JSONDecodeError が発生する。

`utf-8-sig` は先頭にBOMがあれば取り除き、なければ通常のUTF-8として読み込む。なお、Shift_JISなど別の文字コードに自動対応する機能ではない。

## 4. 動作確認用の最小サンプル

``` python
import json

raw = b"\xef\xbb\xbf" + b'{"count": 100}'

for encoding in ("utf-8", "utf-8-sig"):
    text = raw.decode(encoding)
    print(encoding, repr(text))

    try:
        print(json.loads(text))
    except json.JSONDecodeError as e:
        print(e)
```

想定結果：

``` text
utf-8 '\ufeff{"count": 100}'
Unexpected UTF-8 BOM (decode using utf-8-sig): line 1 column 1 (char 0)
utf-8-sig '{"count": 100}'
{'count': 100}
```

※ JSONの解析にバイト列を直接渡す場合は挙動が異なる。この例はテキストとして読み込む場合を対象とする。

## 5. VS Codeで文字コードを確認する方法

JSONファイルを開き、画面右下の文字コード表示を確認する。

-   `UTF-8`：BOMなし
-   `UTF-8 with BOM`：BOMあり

通常のVS Codeの既定設定ではUTF-8（BOMなし）で保存される。文字コード表示をクリックし、「エンコード付きで保存」を選択することで保存形式を変更できる。

## 6. 業務アプリでの実装例

客先担当者も編集するJSON設定ファイルでは、別のエディタによってBOMが付加される可能性がある。そのため、読み込みには `utf-8-sig` を採用するとよい。

``` python
import json
from pathlib import Path

SETTING_DIR = Path(__file__).resolve().parent / "settings"


def load_setting(filename):
    with (SETTING_DIR / filename).open(encoding="utf-8-sig") as f:
        data = json.load(f)

    return {
        key: value
        for key, value in data.items()
        if key != "_comment"
    }
```

この例ではJSONの最上位が辞書であることを前提とし、説明用の `_comment` キーを除外して返す。BOMへの対応とコメント用キーの除外は別々の処理である。

## 7. 書き込み時の注意点

`utf-8-sig` を新規ファイルへの書き込みに使用すると、先頭にBOMが付加される。

JSONの相互運用性を高めるため、通常はBOMなしのUTF-8で書き込む。

``` python
with open("setting.json", "w", encoding="utf-8") as f:
    json.dump(data, f, ensure_ascii=False, indent=4)
```

`ensure_ascii=False` は日本語などをそのまま出力するための指定であり、BOMとは関係がない。

## 8. 今後の推奨運用方針

  用途                                           推奨する encoding
  ---------------------------------------------- -------------------
  客先などが編集するJSON設定ファイルの読み込み   `utf-8-sig`
  JSONファイルの書き込み                         `utf-8`
  自分で管理するBOMなしテキストファイル          `utf-8`

すべての読み込みで `utf-8-sig` が必須というわけではない。BOMなしであることが保証されている場合は `utf-8` で十分である。また、BOM対応だけでJSONの構文エラーや設定値の不備を防げるわけではない。

## 9. まとめ

**読み込みは柔軟に、書き込みは標準的な形式で。**

JSON設定ファイルを読み込む際に `utf-8-sig` を指定しておけば、BOMの有無に起因するトラブルを予防できる。客先担当者が設定ファイルを編集する業務アプリにおいて、堅牢性を高めるための小さな工夫である。

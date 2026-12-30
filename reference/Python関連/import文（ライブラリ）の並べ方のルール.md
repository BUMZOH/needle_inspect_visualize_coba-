# Pythonのimport文（ライブラリ）の並べ方のルール

## 1. 目的

import文の記述方法を統一し、プログラムの可読性と保守性を向上させる。
特に業務アプリでは、標準ライブラリ、外部ライブラリ、自作モジュールを明確に区別し、実行環境に必要な依存関係を把握しやすくする。

## 2. 基本ルール

1. 標準ライブラリを最初に記述する。
2. 外部ライブラリを次に記述する。
3. 自作モジュールを最後に記述する。
4. グループ間には空行を1行入れる。
5. 各グループ内では `import` を先に、`from ... import ...` を後に記述する。
6. それぞれモジュール名のアルファベット順に並べる。
7. 原則としてimport文はファイルの先頭付近（モジュールのdocstringなどの後）にまとめる。

## 3. グループの分類

| グループ | 説明 | 例 |
| --- | --- | --- |
| 標準ライブラリ | Pythonに標準で付属するライブラリ | json、queue、threading、pathlib |
| 外部ライブラリ | pipなどで別途インストールするライブラリ | matplotlib、pygame、keyboard |
| 自作モジュール | アプリやプロジェクト内で作成したモジュール | database、excel_manager、kv_com |

標準ライブラリは原則としてpipによるインストールが不要である。ただし、tkinterなどはPythonの配布形態によって利用できない場合もある。

## 4. 記述例

```python
import json
import queue
import threading
import tkinter as tk
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from pathlib import Path
from tkinter import messagebox
from typing import Any

import keyboard
import matplotlib
import pygame
import pythoncom
from matplotlib.axes import Axes
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
from matplotlib.ticker import MaxNLocator

import database
import excel_manager
import kv_com
```

空行によって3グループを区別する。グループ内の `import` と `from ... import ...` の間には空行を入れない。

## 5. アルファベット順の判断基準

読み込むモジュール名を基準にする。別名（alias）や読み込むクラス名を基準にはしない。

```python
import threading
import tkinter as tk
from datetime import datetime
from pathlib import Path
```

`tkinter as tk` は `tkinter` として、`from pathlib import Path` は `pathlib` として並べる。
同一ライブラリのサブモジュールも、モジュールの完全な名前を基準に並べる。

```python
from matplotlib.axes import Axes
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
from matplotlib.ticker import MaxNLocator
```

複数の独立したモジュールを1行でimportすることは避ける。

```python
# 非推奨
import json, queue

# 推奨
import json
import queue
```

一方、同じモジュールから複数の名前を読み込む場合は1行にまとめてもよい。

```python
from concurrent.futures import ThreadPoolExecutor, as_completed
```

## 6. 外部ライブラリとrequirements.txt

外部ライブラリをまとめることで、アプリの依存関係を確認しやすくなる。
ただし、import名とpipでのインストール名が一致するとは限らない。

| import名 | インストール名 |
| --- | --- |
| keyboard | keyboard |
| matplotlib | matplotlib |
| pygame | pygame |
| pythoncom | pywin32 |

インストール例（仮想環境を有効化した状態）：

```powershell
python -m pip install keyboard matplotlib pygame pywin32
```

業務アプリでは、動作確認済みのバージョンをrequirements.txtで管理する。import文だけでは依存パッケージの全体やバージョンは確定できないため、requirements.txtの代わりにはならない。

## 7. 並べ方を統一するメリット

- 標準・外部・自作の区別が一目で分かる。
- 必要なモジュールを探しやすい。
- 重複したimport文に気づきやすい。
- 新しいimport文を追加する位置に迷わない。
- プログラムごとの表記の揺れを防げる。
- Gitで変更箇所を確認しやすい。

## 8. PEP 8との関係

PythonのスタイルガイドであるPEP 8では、標準ライブラリ、サードパーティライブラリ、ローカルアプリケーションのimportをこの順序でグループ化し、グループ間に空行を入れることを推奨している。

一方、各グループ内で `import` を先にすることやアルファベット順にすることは、PEP 8の必須規則ではない。本資料では可読性と統一性を重視した独自の開発標準として採用する。

参考：[PEP 8 — Imports](https://peps.python.org/pep-0008/#imports)

## 9. 自動整列ツール

isortやRuffなどを利用すると、import文を自動整列できる。ただし、設定によって並び方が異なることがある。自動整列を導入する場合は、本ルールとの整合性を確認する。

小規模なアプリでは手動で整理するだけでも十分であり、ツールの導入は必須ではない。

## 10. 例外と注意事項

import文は単なる宣言ではなく、モジュールの初期化処理を実行することがある。そのため、順序を変更すると動作に影響する場合もある。

例えば、Matplotlibのバックエンド設定が必要な場合は、関連モジュールの読み込みより前に設定する必要があることがある。また、循環import対策などのために関数内でimportする場合もある。

特別な理由がある場合は本ルールより正常動作を優先し、必要に応じてコメントで理由を残す。既存アプリのimport順序を変更した後は動作確認を行う。

## 11. 開発標準のまとめ

```text
標準ライブラリ
    import                 アルファベット順
    from ... import ...    アルファベット順

外部ライブラリ
    import                 アルファベット順
    from ... import ...    アルファベット順

自作モジュール
    import                 アルファベット順
    from ... import ...    アルファベット順
```

**標準・外部・自作の3グループに分け、グループ間は空行1行。各グループ内はimport形式ごとにアルファベット順。**

シンプルで判断に迷わないルールを継続して適用することを重視する。

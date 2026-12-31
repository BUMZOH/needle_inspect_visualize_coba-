# Pythonバージョン変更前のライブラリ互換性確認

## 1. 目的

Pythonのバージョンを変更する前に、業務アプリで使用する外部ライブラリが新しいPython環境にインストール可能かを確認する。実際のインストールやソースコードからのビルドは行わず、pipの標準機能を利用する。

今回の運用では専用バッチファイルを作らず、次のコマンドとrequirements.txtのコメントアウトだけで確認する。

## 2. 標準コマンド

```powershell
py -3.14 -m pip install --dry-run --only-binary=:all: --ignore-installed -r requirements.txt
```

WindowsのPowerShellやコマンドプロンプトで、requirements.txtが存在するフォルダに移動して実行する。対象のPythonとpipがインストールされていることが前提である。インターネット接続（または利用可能なパッケージ配布元）も必要になる。

Python 3.13を確認する場合は次のように変更する。

```powershell
py -3.13 -m pip install --dry-run --only-binary=:all: --ignore-installed -r requirements.txt
```

## 3. コマンドの各要素

| 要素 | 意味 |
|---|---|
| `py` | WindowsのPythonランチャー（または対応するPython管理コマンド） |
| `-3.14` | Python 3.14系を明示的に選択する |
| `-m pip` | 選択したPythonでpipモジュールを実行する |
| `install` | インストール候補の選択と依存関係の解決を行う |
| `--dry-run` | 実際のインストールを行わない |
| `--only-binary=:all:` | 全パッケージについてソース配布物を禁止する |
| `--ignore-installed` | インストール済みパッケージを無視して候補を解決する |
| `-r requirements.txt` | requirements.txtから要求事項を読み込む |

### 3.1. py -3.14

PCに複数のPythonが存在していても、3.14系を明示して実行できる。パッチバージョンまで固定する指定ではない。

```powershell
py -3.14 --version
py -3.14 -m pip --version
```

この2つで対象Pythonとpipを確認できる。従来のWindows Pythonランチャーでは、仮想環境が有効でも明示的なバージョン指定が優先される。VS Codeの選択中のインタープリタや単独のpipコマンドに依存しない確認方法である。

### 3.2. -m pip install

`-m` は指定したモジュールをスクリプトとして実行するオプションである。`py -3.14 -m pip` と書くことで、対象Pythonに属するpipを利用する。

`install` は通常インストールを実行するサブコマンドだが、今回は後述のdry-runによって候補の解決だけを行う。

### 3.3. --dry-run

dry-runとは、本番の変更を行わずに処理を試すことである。pipは要求されたパッケージと依存関係を調べ、インストール予定の一覧を表示する。

既存のライブラリを追加・削除・更新しない。ただし配布元への通信、メタデータやwheelのダウンロード、キャッシュや一時ファイルへの書き込みは発生し得る。完全なオフライン処理ではない。

### 3.4. --only-binary=:all:

`--only-binary` はソース配布物を使用しないよう指定するオプションである。`:all:` はすべてのパッケージを意味し、直接指定したライブラリだけでなく依存ライブラリにも適用される。

Pythonパッケージには主に次の配布形式がある。

| 形式 | 特徴 |
|---|---|
| wheel（.whl） | インストール用に準備された配布物。通常はインストール時のコンパイル不要 |
| sdist（.tar.gzなど） | ソース配布物。インストール時にビルドが必要になることがある |

wheelは必ずしも機械語を含むわけではない。純粋なPythonコードだけのwheelも存在する。

通常のpip installでは適合するwheelがなければsdistからビルドを試みる場合がある。C/C++コンパイラやビルド用ライブラリが必要になり、エラーになることもある。今回の指定ではその経路を禁止し、適合するwheelがなければ失敗として扱う。

これは業務アプリの安定運用を重視した意図的に厳しい判定である。wheelがないことは、ソースからビルドしても動作しないことを意味しない。

### 3.5. --ignore-installed

すでにインストール済みのライブラリを無視して依存関係を解決する。既存環境に偶然存在するパッケージによって確認が省略されることを防ぎ、新規環境への導入に近い条件で確認できる。

ただし完全な新規仮想環境を作るわけではなく、pipの設定や配布元などは現在の実行条件に従う。単独で通常のinstallに使用すると既存環境に影響する可能性があるため、今回の用途では必ず`--dry-run`と組み合わせる。

### 3.6. -r requirements.txt

`-r`（`--requirement`）は要求ファイルを読み込むオプションである。

```text
ping3
matplotlib
pygame
xlwings
keyboard
```

バージョンを指定しない場合、pipは条件を満たす候補を選ぶ。既存アプリの移行を検証する場合は、実際に使用しているバージョンを指定したrequirements.txtを使用するとよい。

```text
pygame==2.6.1
keyboard==0.13.5
```

## 4. 実際の確認結果（Python 3.14）

今回の実験ではpygameで次のエラーが発生した。

```text
ERROR: Could not find a version that satisfies the requirement pygame (from versions: none)
ERROR: No matching distribution found for pygame
```

これは現在のPython・Windows・CPUアーキテクチャ・配布元・指定条件に適合する配布候補が見つからなかったことを示す。今回のwheel限定条件ではpygameを導入できないと判定する。

pipは全体の依存関係を解決するため、途中で解決不能になると処理を終了する。後続のxlwingsやkeyboardが未対応という意味ではない。

## 5. エラーが出た場合の運用

エラーになったライブラリの行を一時的にコメントアウトする。`#`から始まる行はpipの要求ファイルではコメントとして扱われる。

```text
ping3
matplotlib
#pygame
xlwings
keyboard
```

同じコマンドを再実行する。別のエラーが出た場合も原因を確認し、必要に応じて繰り返す。依存ライブラリが原因の場合は、それを要求している直接のライブラリを調べる。通信障害やバージョン競合の場合は単純に非対応と判断しない。

確認終了後はコメントアウトを元に戻す。確認用のコピーを使用してもよい。必要なライブラリを除外したまま正式なrequirements.txtとして運用しないこと。

## 6. 成功時の出力の読み方

| 表示 | 意味 |
|---|---|
| Collecting | パッケージの候補を調査中 |
| Using cached | キャッシュを利用 |
| Downloading | 配布物やメタデータを取得中 |
| Would install | インストール予定の一覧（実際には未インストール） |
| ERROR | 処理に失敗 |
| notice | pipの更新案内など。必ずしもエラーではない |

今回pygameを除外した結果、最後に`Would install`が表示された。選択された直接依存はping3 5.1.6、matplotlib 3.11.2、xlwings 0.37.17、keyboard 0.13.5であった。numpyやpywin32などを含め合計15パッケージの候補が解決された。これらは今回の実測値であり、将来も同じバージョンが選ばれるとは限らない。

PowerShellでは実行直後に終了コードも確認できる。

```powershell
$LASTEXITCODE
```

0は正常終了、0以外は失敗を示す。

## 7. wheelファイル名の読み方

今回の出力例：

```text
ping3-5.1.6-py3-none-any.whl.metadata
matplotlib-3.11.2-cp314-cp314-win_amd64.whl.metadata
```

末尾の`.metadata`はwheelのメタデータを示す。wheel本体のファイル名は`.whl`までである。

| タグ | 意味 |
|---|---|
| py3 | Python 3向け |
| none | 特定のABIに依存しない |
| any | 特定のプラットフォームに依存しない |
| cp314（Pythonタグ） | CPython 3.14向け |
| cp314（ABIタグ） | CPython 3.14のABI向け |
| win_amd64 | Windows x86-64向け |

ABIはバイナリレベルでの互換性に関する取り決めである。なお、py3タグでもRequires-Pythonなどの別の条件によって利用できるPythonバージョンが制限される場合がある。またabi3など、複数のPythonバージョンで使用できるwheelもある。

## 8. 依存関係の確認

requirements.txtにmatplotlibを指定するとnumpy、pillowなども候補になる。xlwingsではWindows環境でpywin32も候補になる。

```text
requirements.txt
├── matplotlib
│   ├── numpy
│   ├── pillow
│   └── その他の依存ライブラリ
└── xlwings
    └── pywin32
```

一括確認では、これらの依存ライブラリを含めて条件を満たす組み合わせを探索する。ただしエラーで除外したライブラリとの競合は確認できない。

## 9. 確認できる範囲と限界

| 項目 | 判定 |
|---|---|
| PythonバージョンやOSに適合するwheelの候補 | 確認可能 |
| 宣言された依存関係の解決 | 確認可能 |
| 宣言されたバージョン条件の競合 | 確認可能 |
| 実際のインストール成功 | 保証されない |
| importの成功 | 確認できない |
| APIの仕様変更・実行時の不具合 | 確認できない |
| Excel、PLC、音声再生などの実機動作 | 確認できない |

通信エラー、配布元の設定、認証、バージョン固定などによっても失敗する。成功は実行時の完全な互換性を保証しない。

## 10. 業務アプリのPythonバージョン変更手順

1. 新しいPythonを追加インストールする。既存環境は残す。
2. 標準コマンドでrequirements.txtを一括確認する。
3. エラーがあれば原因を調べ、一時的なコメントアウトで残りを確認する。
4. 必須ライブラリが導入できない場合は、Pythonの変更を見送るか代替策を検討する。
5. 全必須ライブラリを含むrequirements.txtで改めて確認する。
6. 新しい仮想環境を作成し、実際にインストールする。
7. importとアプリの実機動作を検証する。
8. 動作確認済みのPythonバージョンをREADME.mdに記録し、正式採用する。

今回のpygameの事例ではPython 3.13を使用する方針とした。既存の3.14仮想環境の中身を入れ替えるのではなく、3.13用の仮想環境を新規作成する。

## 11. まとめ

覚えておくコマンドは次の1行でよい。

```powershell
py -3.14 -m pip install --dry-run --only-binary=:all: --ignore-installed -r requirements.txt
```

実際にインストールせず、ソースからのビルドも行わず、インストール済みライブラリに依存しない条件で確認する。エラー時は一時的なコメントアウトで残りを調べる。専用ツールを自作せず、pipの標準機能でシンプルに運用する。

**Python本体の安定性と、アプリケーション実行環境全体の安定性は別である。**

## 参考資料

- [pip install 公式ドキュメント](https://pip.pypa.io/en/stable/cli/pip_install/)
- [Requirements File Format](https://pip.pypa.io/en/stable/reference/requirements-file-format/)
- [Platform compatibility tags](https://packaging.python.org/en/latest/specifications/platform-compatibility-tags/)

本資料は今回の実行ログとpipの一般的な仕様に基づく。新たなWindows実機検証は行っていない。

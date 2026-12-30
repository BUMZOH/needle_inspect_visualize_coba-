# ExcelからPythonを起動する方法

― VBAのShell関数と外部プロセス連携 ―

## 1. 目的

Excelシートに配置したボタンからPythonプログラムを起動する方法を学ぶ。Windows版Excelを前提とする。Excelを操作画面、Pythonを処理エンジンとして利用することで、既存のVBA資産とPythonの豊富なライブラリを共存させられる。

## 2. 実行の仕組み

``` text
Excelシートのボタン
    ↓
VBAマクロ
    ↓ Shell
Windowsの外部プロセス
    ↓
python.exe または run.bat
    ↓
main.py
```

PythonはExcelとは別のプロセスとして動作する。VBAのShellは原則として非同期であり、Pythonの終了を待たずにVBAの次の命令へ進む。起動するだけならxlwingsやpywin32は不要である。PythonからExcelを操作する段階で初めて、それらのライブラリが必要になる。

## 3. 最小サンプル

`C:\test\main.py` を作成する。

``` python
import time

print("Excelから起動しました！")
time.sleep(5)
```

VBAの標準モジュールに次のコードを記述する。

``` vb
Sub RunPython()
    Shell "py -3.13 C:\test\main.py", vbNormalFocus
End Sub
```

`py -3.13` はPython Launcherを利用して3.13系を指定する例である。該当バージョンがインストールされている必要がある。パッチバージョンまでは固定されない。5秒待機するのはコンソールの表示を確認するためであり、実際の業務処理には不要である。

## 4. Shell関数の仕様

``` vb
taskId = Shell(pathname, windowstyle)
```

-   pathname：実行ファイルと引数を含むコマンド文字列。
-   windowstyle：起動時のウィンドウ表示方法。
-   戻り値：起動したプログラムのタスクID。Pythonの終了コードではない。

  定数                   値 意味
  -------------------- ---- --------------------------
  vbHide                  0 非表示
  vbNormalFocus           1 通常表示・フォーカスあり
  vbMinimizedFocus        2 最小化・フォーカスあり
  vbMaximizedFocus        3 最大化・フォーカスあり
  vbNormalNoFocus         4 通常表示・フォーカスなし
  vbMinimizedNoFocus      6 最小化・フォーカスなし

表示状態は起動先の実装にも依存する。開発中はvbNormalFocusを推奨する。vbHideはエラーを見落とす原因になるため、ログなどを整備してから利用する。

## 5. Pythonのsubprocessとの比較

  VBA                          Python               特徴
  ---------------------------- -------------------- --------------------
  Shell                        subprocess.Popen()   起動後に待機しない
  WScript.Shell.Run（True）    subprocess.run()     終了まで待機する
  WScript.Shell.Run（False）   subprocess.Popen()   終了を待たない

厳密には同一のAPIではない。Popenはプロセスオブジェクトを返し、wait、poll、標準出力の取得などができる。Shellは簡易的な起動機能である。

``` python
import subprocess

process = subprocess.Popen(["py", "-3.13", r"C:\test\main.py"])
```

Pythonでは引数リストを渡せるが、VBAのShellではコマンド文字列を組み立てる点が異なる。

## 6. Excelシートにボタンを配置する

1.  Excelの「ファイル」→「オプション」→「リボンのユーザー設定」で「開発」を有効にする。
2.  Alt + F11でVBAエディタを開く。
3.  対象ブックを選択し、「挿入」→「標準モジュール」を選ぶ。
4.  RunPythonマクロを記述する。
5.  Excelに戻り、「開発」→「挿入」→フォームコントロールの「ボタン」を選ぶ。
6.  シート上でドラッグして配置し、マクロの登録画面でRunPythonを選択する。
7.  ボタンの表示名を「Pythonアプリ起動」などに変更する。
8.  Excelマクロ有効ブック（.xlsm）として保存する。
9.  ボタンを押して動作確認する。

ActiveXではなくフォームコントロールを推奨する。単純な起動ボタンには十分で、構成が簡潔になる。マクロの実行が許可されている必要がある。すべてのマクロを無条件に有効化するのではなく、信頼できる自作ファイルを適切に管理する。会社の管理ポリシーがある場合はそれに従う。

## 7. 仮想環境のPythonを直接実行する

``` text
my_app/
├── .venv/
│   └── Scripts/
│       └── python.exe
├── main.py
├── requirements.txt
└── run.bat
```

``` vb
Sub RunPython()
    Dim command As String
    command = """C:\my_app\.venv\Scripts\python.exe"" " & _
              """C:\my_app\main.py"""
    Shell command, vbNormalFocus
End Sub
```

生成されるコマンド文字列：

``` text
"C:\my_app\.venv\Scripts\python.exe" "C:\my_app\main.py"
```

VBAでは文字列内の引用符を二重にする。Chr(34)を利用してもよい。パスに空白がある場合にも備え、実行ファイルとスクリプトのパスを個別に引用符で囲む。PowerShellで同じコマンドを手入力する場合は先頭に `&` が必要である。

仮想環境を有効化しなくても、そのpython.exeを直接起動できる。ただし作業フォルダは自動的にmain.pyのフォルダにはならない。Python側でPath(**file**)を基準にするか、起動側で作業フォルダを設定する。

## 8. run.bat経由で起動する（推奨）

Excelは起動指示だけを担当し、Python環境の管理はrun.batに任せる。

``` vb
Sub RunPython()
    Shell "cmd.exe /d /s /c """"C:\my_app\run.bat""""", vbNormalFocus
End Sub
```

生成されるコマンドは `cmd.exe /d /s /c ""C:\my_app\run.bat""` である。/cは実行後に終了、/dはAutoRunの無効化、/sは/cに続く引用符の処理を指定する。外側の引用符とパスを囲む引用符を区別する。空白を含むパスを考慮した形である。

既存のrun.batがある場合はそのまま利用する。以下は仮想環境を構築済みとした簡易例である。

``` bat
@echo off
cd /d "%~dp0"
echo Starting Python application...
".venv\Scripts\python.exe" main.py
set "rc=%errorlevel%"
if not "%rc%"=="0" pause
exit /b %rc%
```

`%~dp0` はバッチファイル自身のドライブとフォルダ。正常終了時はコンソールが閉じ、異常終了時はpauseで確認できる。ネットワークのUNCパスを作業フォルダにする場合はcdではなくpushd/popdなどを検討する。仮想環境の構築や依存関係のインストールは既存の起動標準に従う。

## 9. ExcelとPythonを同じフォルダに配置する

``` text
my_app/
├── launcher.xlsm
├── main.py
├── run.bat
├── requirements.txt
└── .venv/
```

``` vb
Sub RunPython()
    Dim batPath As String
    Dim q As String
    q = Chr(34)
    If ThisWorkbook.Path = "" Then
        MsgBox "先にExcelブックを保存してください。"
        Exit Sub
    End If
    batPath = ThisWorkbook.Path & "\run.bat"
    If Dir(batPath) = "" Then
        MsgBox "run.batが見つかりません。"
        Exit Sub
    End If
    Shell "cmd.exe /d /s /c " & q & q & batPath & q & q, vbNormalFocus
End Sub
```

ThisWorkbookはマクロを格納するブック。ActiveWorkbookは現在アクティブなブックであり、別物になる場合がある。ここではマクロとrun.batを同じ場所に配置するためThisWorkbookを使う。PERSONAL.XLSBにマクロを格納する場合は同じ考え方では対象ブックの場所にならない。

保存済みのローカルファイルを前提とする。SharePoint等のURLが返る場合には別途ローカルパスの解決が必要である。移行時は仮想環境をコピーせず、移行先で再構築する。

## 10. Pythonへ引数を渡す

Sheet1のA1に号機番号を入力する例。

``` vb
Sub RunPython()
    Dim machineNo As Long
    machineNo = ThisWorkbook.Worksheets("Sheet1").Range("A1").Value
    Shell "py -3.13 C:\test\main.py " & machineNo, vbNormalFocus
End Sub
```

``` python
import sys

machine_no = int(sys.argv[1])
print(f"対象号機：{machine_no}")
```

sys.argv\[0\]はスクリプト名、sys.argv\[1\]は最初の引数。実務では引数不足や数値変換エラーを検査する。

``` python
import argparse

parser = argparse.ArgumentParser()
parser.add_argument("machine_no", type=int)
args = parser.parse_args()
print(args.machine_no)
```

任意の文字列をコマンドに連結すると、空白、引用符、シェル特殊文字による問題が生じる。特にcmd.exeを経由する場合、セルの文字列を無検証で連結しない。多数の設定値や自由入力はJSONファイル等を介して渡す方法も有効である。

## 11. 同期実行と終了コード

``` vb
Sub RunPythonAndWait()
    Dim wsh As Object
    Dim exitCode As Long
    Set wsh = CreateObject("WScript.Shell")
    exitCode = wsh.Run("py -3.13 C:\test\main.py", 1, True)
    MsgBox "終了コード：" & exitCode
End Sub
```

Runの第2引数は表示スタイル、第3引数は終了待機の有無。Trueなら終了コードを取得できる。Falseなら待機せず、戻り値は子プロセスの終了コードではない。

``` python
import sys

sys.exit(0)  # 正常終了
```

一般に0は正常、非0は異常を表す。同期実行中はExcelの操作がブロックされる。Pythonがxlwingsで呼び出し元Excelを操作する場合、ExcelがVBAの待機中でCOM要求を処理できず、停止やエラーにつながる可能性がある。この構成では非同期起動を推奨する。

## 12. Excelを業務アプリのランチャーにする

``` text
+------------------------------------------+
| 設備管理ツール                           |
| [生産ダッシュボード] [生産実績集計]      |
| [異常履歴表示]       [検査データ分析]    |
| [PLC通信確認]        [DB確認]            |
| [設定ファイル編集]   [日報作成]          |
+------------------------------------------+
```

Excelのセル、書式、ボタンを利用して起動画面を作成できる。個別アプリの起動は各run.batに任せれば、Excel側はPythonのバージョンや依存ライブラリを意識しなくてよい。

## 13. xlwingsによる双方向連携

``` text
Excel → VBA + Shell → Python
Excel ← xlwings + api ← Python
```

Excelを入力・表示画面、Pythonをデータ処理エンジンとして利用できる。例えば次のコードは指定済みのブックを取得して結果を書き込む。

``` python
import xlwings as xw

wb = xw.Book(r"C:\my_app\launcher.xlsm")
sheet = wb.sheets["Sheet1"]
sheet.range("B1").value = "処理完了"
wb.save()
```

対象ブックはフルパスなどで明示的に特定する。xw.Bookは対象が開いていない場合に開くこともあるため、既存ブックだけを操作したい場合は起動中のExcelインスタンスを調べて取得する。複数インスタンスに同じブックが存在する場合は曖昧さを解消する。ユーザーが開いていたExcelを勝手に終了しない。保存はユーザーの未保存変更も含む可能性があるので運用上の合意が必要である。

## 14. 業務運用上の注意点

  問題                     対策
  ------------------------ ----------------------------------------------
  Pythonが起動しない       パス・バージョン・仮想環境を確認
  コンソールがすぐ閉じる   run.batで異常時pause、ログを利用
  相対パスが解決できない   cd /dまたはPath(**file**)を基準にする
  ボタンの連打             必要ならPython側で多重起動を防止
  Excelが編集中            COMエラーを想定し、必要に応じて再試行
  保存できない             読み取り専用、権限、ファイルロックを確認
  マクロが無効             信頼できるファイルの設定と管理ポリシーを確認
  Python処理の失敗         ログ・終了コード・結果通知を設計

Shellが成功してもPython処理の成功を意味しない。非同期処理の完了をExcelに伝えるには、結果セル、結果ファイル、DBなどの明示的な通知手段が必要である。

## 15. 推奨開発標準

  項目                方針
  ------------------- ------------------------------------------
  Excelボタン         フォームコントロール
  外部起動            VBA Shell
  Python起動          原則run.bat経由
  Python環境          アプリごとの仮想環境
  バージョン          READMEに検証済みパッチまで明記
  依存関係            requirements.txtで管理
  パス                ブックやスクリプト自身の場所を基準にする
  実行方式            原則非同期
  ブック形式          VBAを内蔵する場合.xlsm
  Excelへの書き戻し   xlwings、必要に応じて.api

## 16. 参考資料

-   [Microsoft VBA Shell関数](https://learn.microsoft.com/ja-jp/office/vba/language/reference/user-interface-help/shell-function)
-   [Python subprocess](https://docs.python.org/ja/3/library/subprocess.html)
-   [xlwings APIリファレンス](https://docs.xlwings.org/en/stable/api/index.html)

## 17. まとめ

ExcelからPythonを起動するだけなら、VBA標準のShell関数で十分である。ExcelとPythonを別プロセスとして動かすことで、Excelの使いやすい操作画面とPythonの処理能力を組み合わせられる。

**Excelはユーザーインターフェース、Pythonは処理エンジン、run.batは起動環境の管理を担当する。**

今回の最小構成は利用者の環境で起動成功を確認済み。ただし、本資料に追加した引用符処理、終了待機、双方向連携などの個別サンプルは実機検証していない。参考リンクの最新状態も未確認である。実務投入前に対象環境で確認すること。

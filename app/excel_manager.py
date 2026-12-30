from pathlib import Path
from typing import Any

import xlwings as xw

BASE_DIR = Path(__file__).resolve().parent


def get_excel_path(file_path: str) -> Path:
    """Excelファイルの絶対パスを取得する。"""
    return Path(BASE_DIR / file_path).resolve()


def get_book(file_path: str) -> xw.Book:
    """Excelブックを取得する。開いていなければ開く。"""
    excel_path = get_excel_path(file_path)

    return xw.Book(str(excel_path))


def get_next_row(
    sheet: xw.Sheet,
    column: str,
    start_row: int,
) -> int:
    """指定列を基準に、次のデータ入力行を取得する。"""
    # (sheet.cells.last_cell.row はワークシートの最終行→1,048,576行のこと)
    last_row = sheet.range(f"{column}{sheet.cells.last_cell.row}").end("up").row

    return max(last_row + 1, start_row)


def append_alarm_data(
    excel_settings: dict[str, Any],
    alarm_data: dict[str, Any],
) -> None:
    """異常履歴データをExcelに追記して保存する。"""
    book = get_book(excel_settings["file_path"])
    sheet = book.sheets[excel_settings["sheet_name"]]

    columns = excel_settings["columns"]

    # detected_at(記録日時)の列で入力行をサーチする
    row = get_next_row(
        sheet, column=columns["detected_at"], start_row=excel_settings["start_row"]
    )

    for key, column in columns.items():
        sheet.range(f"{column}{row}").value = alarm_data[key]

    book.save()

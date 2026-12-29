import sqlite3
from pathlib import Path

# ----------------------------------------------------------
# region: SETTINGS
# ----------------------------------------------------------
DB_PATH = Path(__file__).resolve().parent / "needle_inspection.db"

# endregion


# ----------------------------------------------------------
# region: FUNCTIONS
# ----------------------------------------------------------
def create_table() -> None:
    """検査結果を保存するテーブルを生成する。"""

    sql = """
        CREATE TABLE IF NOT EXISTS inspection_result (
            lot_no TEXT NOT NULL,
            inspect_machine_no INTEGER NOT NULL,
            part_number TEXT NOT NULL,
            nc_kakoubi TEXT NOT NULL,
            nc_machine_no INTEGER NOT NULL,
            nc_haraidashi INTEGER NOT NULL,
            houden_kakoubi TEXT NOT NULL,
            houden_machine_no INTEGER NOT NULL,
            zenchou_ng INTEGER NOT NULL,
            kiriko_ng INTEGER NOT NULL,
            sunpou_ng INTEGER NOT NULL,
            yokoana_ng INTEGER NOT NULL,
            tateana_ng INTEGER NOT NULL,
            gaikan_ng INTEGER NOT NULL,
            fure_ng INTEGER NOT NULL,
            ok_total INTEGER NOT NULL,
            ng_total INTEGER NOT NULL,
            inspection_total INTEGER NOT NULL,
            recorded_at TEXT NOT NULL,
            PRIMARY KEY (lot_no, inspect_machine_no)
        )
    """

    conn = sqlite3.connect(DB_PATH)

    try:
        conn.execute(sql)
        conn.commit()
    finally:
        conn.close()


def upsert_result(data: dict[str, int | str]) -> None:
    """検査結果を新規登録または更新する。"""

    sql = """
        INSERT INTO inspection_result (
            lot_no,
            inspect_machine_no,
            part_number,
            nc_kakoubi,
            nc_machine_no,
            nc_haraidashi,
            houden_kakoubi,
            houden_machine_no,
            zenchou_ng,
            kiriko_ng,
            sunpou_ng,
            yokoana_ng,
            tateana_ng,
            gaikan_ng,
            fure_ng,
            ok_total,
            ng_total,
            inspection_total,
            recorded_at
        )
        VALUES (
            :lot_no,
            :inspect_machine_no,
            :part_number,
            :nc_kakoubi,
            :nc_machine_no,
            :nc_haraidashi,
            :houden_kakoubi,
            :houden_machine_no,
            :zenchou_ng,
            :kiriko_ng,
            :sunpou_ng,
            :yokoana_ng,
            :tateana_ng,
            :gaikan_ng,
            :fure_ng,
            :ok_total,
            :ng_total,
            :inspection_total,
            :recorded_at
        )
        ON CONFLICT (lot_no, inspect_machine_no)
        DO UPDATE SET
            part_number = excluded.part_number,
            nc_kakoubi = excluded.nc_kakoubi,
            nc_machine_no = excluded.nc_machine_no,
            nc_haraidashi = excluded.nc_haraidashi,
            houden_kakoubi = excluded.houden_kakoubi,
            houden_machine_no = excluded.houden_machine_no,
            zenchou_ng = excluded.zenchou_ng,
            kiriko_ng = excluded.kiriko_ng,
            sunpou_ng = excluded.sunpou_ng,
            yokoana_ng = excluded.yokoana_ng,
            tateana_ng = excluded.tateana_ng,
            gaikan_ng = excluded.gaikan_ng,
            fure_ng = excluded.fure_ng,
            ok_total = excluded.ok_total,
            ng_total = excluded.ng_total,
            inspection_total = excluded.inspection_total,
            recorded_at = excluded.recorded_at
    """

    conn = sqlite3.connect(DB_PATH)

    try:
        conn.execute(sql, data)
        conn.commit()
    finally:
        conn.close()


# endregion

# ----------------------------------------------------------
# region: ENTRY POINT
# ----------------------------------------------------------
if __name__ == "__main__":
    create_table()
    print(f"データベース生成確認完了: {DB_PATH}")


# endregion

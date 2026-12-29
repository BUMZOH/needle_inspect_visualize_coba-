import random
from datetime import datetime

import database

dummy_result: dict[str, int] = {
    "zenchou_ng": random.randint(0, 10),
    "kiriko_ng": random.randint(0, 20),
    "sunpou_ng": random.randint(0, 80),
    "yokoana_ng": random.randint(0, 50),
    "tateana_ng": random.randint(0, 50),
    "gaikan_ng": random.randint(0, 10),
    "fure_ng": random.randint(0, 70),
}

dummy_db_data: dict[str, int | str] = {
    "lot_no": "261222-900-1",
    "inspect_machine_no": 586,
    "part_number": "298533-0020",
    "nc_kakoubi": "2026-12-22",
    "nc_machine_no": 900,
    "nc_haraidashi": 1,
    "houden_kakoubi": "2026-12-25",
    "houden_machine_no": 950,
    **dummy_result,
    "ok_total": 7800,
    "ng_total": 100,
    "inspection_total": 7900,
    "recorded_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
}

dummy_alarm_data = {
    "inspect_machine_no": 557,
    "lot_no": "TEST-001",
    "inspection_item": "zenchou_ng",
    "part_number": "298533-0020",
    "alarm_threshold": 100,
    "ng_count": 105,
    "inspection_total": 2601,
    "detected_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
}


if __name__ == "__main__":
    database.create_table()

    # database.upsert_result(dummy_db_data)
    # print("ダミーデータ保存完了")
    # for key,value in dummy_db_data.items():
    #     print(f"{key}: {value}")

    result = database.insert_alarm_history(dummy_alarm_data)
    print(f"異常履歴の新規登録: {result}")

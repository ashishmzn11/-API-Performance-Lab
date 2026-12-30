
import json
import pandas as pd

from concurrent.futures import ThreadPoolExecutor, as_completed
from engine.api_client import APIClient


def execute_one(case):

    client = APIClient(timeout=30)

    try:
        return client.execute_test(case)
    finally:
        client.close()


def run_bulk_tests(excel_file, max_workers=10):

    df = pd.read_excel(excel_file)

    required = [
        "Test_Name",
        "Method",
        "URL",
        "Expected_Status"
    ]

    for col in required:
        if col not in df.columns:
            raise ValueError(f"Missing column: {col}")

    cases = []

    for _, row in df.iterrows():

        if pd.isna(row["URL"]):
            continue

        def parse_json(value):
            if pd.isna(value) or not str(value).strip():
                return {}
            return json.loads(value)

        cases.append({
            "name": str(row["Test_Name"]),
            "method": str(row["Method"]).upper().strip(),
            "url": str(row["URL"]).strip(),
            "expected_status": int(row["Expected_Status"]),
            "headers": parse_json(row.get("Headers")),
            "payload": parse_json(row.get("Payload")),
            "expected_keys": [
                key.strip()
                for key in str(
                    row.get("Expected_Keys", "")
                ).split(",")
                if key.strip() and key.strip() != "nan"
            ]
        })

    results = [None] * len(cases)

    with ThreadPoolExecutor(max_workers=max_workers) as executor:

        future_map = {
            executor.submit(execute_one, case): index
            for index, case in enumerate(cases)
        }

        for future in as_completed(future_map):

            index = future_map[future]

            try:
                results[index] = future.result()

            except Exception as error:
                case = cases[index]

                results[index] = {
                    "test_name": case["name"],
                    "method": case["method"],
                    "url": case["url"],
                    "status_code": None,
                    "expected_status": case["expected_status"],
                    "response_time_ms": 0,
                    "result": "FAIL",
                    "error": str(error),
                    "response": ""
                }

    return results

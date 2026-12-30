
import requests
import time


class APIClient:

    def __init__(self, timeout=30):
        self.timeout = timeout
        self.session = requests.Session()

    def execute_test(self, test_case):

        result = {
            "test_name": test_case.get("name"),
            "method": test_case.get("method"),
            "url": test_case.get("url"),
            "status_code": None,
            "expected_status": test_case.get(
                "expected_status", 200
            ),
            "response_time_ms": 0,
            "result": "FAIL",
            "error": "",
            "response": ""
        }

        try:

            start = time.perf_counter()

            response = self.session.request(
                method=test_case["method"],
                url=test_case["url"],
                headers=test_case.get("headers", {}),
                json=test_case.get("payload"),
                timeout=self.timeout
            )

            end = time.perf_counter()

            result["response_time_ms"] = round(
                (end - start) * 1000, 2
            )

            result["status_code"] = response.status_code
            result["response"] = response.text[:5000]

            errors = []

            if response.status_code != result["expected_status"]:
                errors.append("Status code mismatch")

            expected_keys = test_case.get("expected_keys", [])

            if expected_keys:

                try:
                    data = response.json()

                    if not isinstance(data, dict):
                        errors.append("Expected JSON object")
                    else:
                        for key in expected_keys:
                            if key not in data:
                                errors.append(
                                    f"Missing key: {key}"
                                )

                except ValueError:
                    errors.append("Invalid JSON response")

            if not errors:
                result["result"] = "PASS"
            else:
                result["error"] = "; ".join(errors)

        except requests.exceptions.RequestException as error:
            result["error"] = str(error)

        return result

    def close(self):
        self.session.close()

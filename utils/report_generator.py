
import os
import pandas as pd

from datetime import datetime
from html import escape


class ReportGenerator:

    def generate_reports(self, results):

        if not results:
            return None

        os.makedirs("reports", exist_ok=True)

        timestamp = datetime.now().strftime(
            "%Y%m%d_%H%M%S"
        )

        df = pd.DataFrame(results)

        total = len(df)
        passed = (df["result"] == "PASS").sum()
        failed = total - passed

        excel_path = f"reports/API_Report_{timestamp}.xlsx"

        summary = pd.DataFrame({
            "Metric": ["Total", "Passed", "Failed"],
            "Value": [total, passed, failed]
        })

        with pd.ExcelWriter(excel_path) as writer:
            df.to_excel(
                writer,
                sheet_name="Test Results",
                index=False
            )
            summary.to_excel(
                writer,
                sheet_name="Summary",
                index=False
            )

        html_path = f"reports/API_Report_{timestamp}.html"

        rows = ""

        for item in results:
            rows += f"""
            <tr>
                <td>{escape(str(item['test_name']))}</td>
                <td>{escape(str(item['method']))}</td>
                <td>{escape(str(item['status_code']))}</td>
                <td>{item['response_time_ms']} ms</td>
                <td>{escape(str(item['result']))}</td>
                <td>{escape(str(item['error']))}</td>
            </tr>
            """

        html = f"""
        <html>
        <head>
        <title>API Test Report</title>
        <style>
        body {{font-family:Arial;padding:20px}}
        table {{border-collapse:collapse;width:100%}}
        th,td {{border:1px solid #ddd;padding:10px}}
        th {{background:#222;color:white}}
        </style>
        </head>
        <body>
        <h1>API Automation Report</h1>
        <h3>Total: {total}</h3>
        <h3>Passed: {passed}</h3>
        <h3>Failed: {failed}</h3>
        <table>
        <tr>
        <th>Name</th><th>Method</th><th>Status</th>
        <th>Time</th><th>Result</th><th>Error</th>
        </tr>
        {rows}
        </table>
        </body>
        </html>
        """

        with open(html_path, "w", encoding="utf-8") as file:
            file.write(html)

        return {
            "excel": excel_path,
            "html": html_path
        }

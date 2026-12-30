
import streamlit as st
import pandas as pd
import plotly.express as px
import time

from engine.bulk_runner import run_bulk_tests
from utils.report_generator import ReportGenerator


# ---------------- PAGE CONFIG ----------------

st.set_page_config(
    page_title="API Performance Lab",
    page_icon="🧪",
    layout="wide",
    initial_sidebar_state="expanded"
)


# ---------------- CUSTOM CSS ----------------

st.markdown("""
<style>

.main {
    background-color: #f5f7fb;
}

.block-container {
    padding-top: 2rem;
}

.hero {
    padding: 25px;
    border-radius: 15px;
    background: linear-gradient(120deg, #101d36, #24527a);
    color: white;
    margin-bottom: 25px;
}

.hero h1 {
    color: white;
    font-size: 30px;
}

.hero p {
    color: #dbeafe;
}

div[data-testid="stMetric"] {
    background: white;
    padding: 18px;
    border-radius: 12px;
    border: 1px solid #e5e7eb;
    box-shadow: 0 2px 5px rgba(0,0,0,0.04);
}

.critical {
    background: #fee2e2;
    color: #991b1b;
    padding: 15px;
    border-radius: 10px;
    border: 1px solid #fecaca;
}

.warning {
    background: #fef3c7;
    color: #92400e;
    padding: 15px;
    border-radius: 10px;
}

</style>
""", unsafe_allow_html=True)


# ---------------- SESSION STATE ----------------

if "results" not in st.session_state:
    st.session_state["results"] = None

if "files" not in st.session_state:
    st.session_state["files"] = None


# ---------------- HEADER ----------------

st.markdown("""
<div class="hero">

<h1>🧪 API Performance Lab</h1>

<p>
Bulk API Automation | Performance Monitoring |
Critical API Detection | Reports
</p>

</div>
""", unsafe_allow_html=True)


# ---------------- SIDEBAR ----------------

with st.sidebar:

    st.title("⚙️ Test Configuration")

    uploaded_file = st.file_uploader(
        "Upload API Excel File",
        type=["xlsx"]
    )

    workers = st.select_slider(
        "Parallel Requests",
        options=[1, 5, 10, 15, 20],
        value=5
    )

    timeout = st.number_input(
        "Request Timeout (seconds)",
        min_value=30,
        max_value=300,
        value=180,
        step=30
    )

    critical_limit = 120

    st.info(
        "CRITICAL: Response time >= 120 seconds"
    )

    run_button = st.button(
        "🚀 Run All API Tests",
        type="primary",
        use_container_width=True
    )

    st.divider()

    st.caption("Start with 5 workers. Increase concurrency only when authorized.")


# ---------------- RUN TESTS ----------------

if run_button:

    if uploaded_file is None:

        st.error("Please upload Excel file.")

    else:

        try:

            progress = st.progress(0)
            status = st.empty()

            with st.spinner("Running API tests..."):

                # Existing runner interface
                results = run_bulk_tests(
                    uploaded_file,
                    max_workers=workers
                )

            progress.progress(100)
            status.success("Testing completed!")

            st.session_state["results"] = results

            report = ReportGenerator()

            st.session_state["files"] = (
                report.generate_reports(results)
            )

            st.success("All API tests completed!")

        except Exception as error:

            st.error(f"Testing Error: {error}")


# ---------------- RESULTS ----------------

if st.session_state["results"] is not None:

    results = st.session_state["results"]

    df = pd.DataFrame(results)

    # Support existing lowercase result fields
    # and normalize them for the dashboard.
    aliases = {
        "test_name": "test_name",
        "method": "method",
        "url": "url",
        "status_code": "status_code",
        "response_time_ms": "response_time_ms",
        "result": "result",
        "error": "error"
    }

    for column in aliases:
        if column not in df.columns:
            df[column] = None

    df["response_time_ms"] = pd.to_numeric(
        df["response_time_ms"],
        errors="coerce"
    )

    df["response_time_seconds"] = (
        df["response_time_ms"] / 1000
    )

    # Critical classification
    df["severity"] = "NORMAL"

    df.loc[
        df["response_time_seconds"] >= critical_limit,
        "severity"
    ] = "CRITICAL"

    df.loc[
        (df["response_time_seconds"] >= 30) &
        (df["response_time_seconds"] < critical_limit),
        "severity"
    ] = "WARNING"

    # Timeouts are also critical.
    timeout_mask = df["error"].fillna("").astype(str).str.contains(
        "timeout", case=False
    )

    df.loc[timeout_mask, "severity"] = "CRITICAL"

    # Failed API classification
    failed_mask = df["result"].fillna("").astype(str).str.upper() != "PASS"

    df.loc[
        failed_mask & (df["severity"] != "CRITICAL"),
        "severity"
    ] = "HIGH"

    # ---------------- METRICS ----------------

    total = len(df)

    passed = (
        df["result"].fillna("").astype(str).str.upper() == "PASS"
    ).sum()

    failed = total - passed

    critical = (
        df["severity"] == "CRITICAL"
    ).sum()

    warnings = (
        df["severity"] == "WARNING"
    ).sum()

    valid_times = df["response_time_seconds"].dropna()

    avg_time = (
        valid_times.mean()
        if not valid_times.empty else 0
    )

    st.divider()

    st.subheader("📊 API Test Overview")

    c1, c2, c3, c4, c5 = st.columns(5)

    c1.metric("Total APIs", total)

    c2.metric(
        "Passed",
        int(passed),
        delta=f"{passed / total:.1%}" if total else None
    )

    c3.metric("Failed", int(failed))

    c4.metric(
        "Critical",
        int(critical),
        delta=">= 120 sec",
        delta_color="inverse"
    )

    c5.metric(
        "Avg Response",
        f"{avg_time:.2f} sec"
    )

    # ---------------- CRITICAL ALERT ----------------

    st.divider()

    st.subheader("🚨 Performance Alerts")

    if critical > 0:

        st.markdown(
            f"""
            <div class="critical">
            <b>CRITICAL ALERT</b><br>
            {critical} API(s) took 120 seconds or more,
            or timed out. Investigate these endpoints first.
            </div>
            """,
            unsafe_allow_html=True
        )

    elif warnings > 0:

        st.markdown(
            f"""
            <div class="warning">
            <b>WARNING</b><br>
            {warnings} API(s) took between 30 and 120 seconds.
            </div>
            """,
            unsafe_allow_html=True
        )

    else:

        st.success("No slow or critical APIs detected.")

    # ---------------- TABS ----------------

    tab1, tab2, tab3, tab4 = st.tabs([
        "📋 All Results",
        "🚨 Critical APIs",
        "📈 Performance",
        "📥 Reports"
    ])

    # ---------------- TAB 1 ----------------

    with tab1:

        st.subheader("API Test Results")

        f1, f2, f3 = st.columns(3)

        result_filter = f1.selectbox(
            "Result",
            ["All", "PASS", "FAIL"]
        )

        severity_filter = f2.selectbox(
            "Severity",
            ["All", "CRITICAL", "HIGH", "WARNING", "NORMAL"]
        )

        method_options = ["All"] + sorted(
            df["method"].dropna().astype(str).unique().tolist()
        )

        method_filter = f3.selectbox(
            "HTTP Method",
            method_options
        )

        filtered = df.copy()

        if result_filter != "All":
            filtered = filtered[
                filtered["result"].fillna("").astype(str).str.upper()
                == result_filter
            ]

        if severity_filter != "All":
            filtered = filtered[
                filtered["severity"] == severity_filter
            ]

        if method_filter != "All":
            filtered = filtered[
                filtered["method"].astype(str) == method_filter
            ]

        st.dataframe(
            filtered,
            use_container_width=True,
            hide_index=True
        )

    # ---------------- TAB 2 ----------------

    with tab2:

        st.subheader("🚨 Critical API Details")

        critical_df = df[
            df["severity"] == "CRITICAL"
        ]

        if critical_df.empty:

            st.success("No critical APIs found.")

        else:

            st.dataframe(
                critical_df,
                use_container_width=True,
                hide_index=True
            )

            st.markdown("### 🔍 Performance Investigation")

            st.write("""
            Recommended checks:

            1. Backend API execution logs.
            2. Database slow queries and missing indexes.
            3. Third-party API response time.
            4. Large request/response payloads.
            5. Network latency and server resource usage.
            6. Pagination and unnecessary database queries.
            """)

    # ---------------- TAB 3 ----------------

    with tab3:

        st.subheader("📈 Response Time Analysis")

        chart_df = df.dropna(
            subset=["response_time_seconds"]
        ).copy()

        if not chart_df.empty:

            chart = px.bar(
                chart_df.sort_values(
                    "response_time_seconds",
                    ascending=False
                ),
                x="test_name",
                y="response_time_seconds",
                color="severity",
                title="API Response Time (Seconds)",
                hover_data=["method", "url", "status_code"]
            )

            chart.add_hline(
                y=120,
                line_dash="dash",
                annotation_text="CRITICAL: 120 sec"
            )

            chart.update_layout(
                xaxis_title="API",
                yaxis_title="Response Time (Seconds)",
                xaxis_tickangle=-45,
                height=500
            )

            st.plotly_chart(
                chart,
                use_container_width=True
            )

            a, b, c = st.columns(3)

            a.metric(
                "Fastest API",
                f"{chart_df['response_time_seconds'].min():.2f}s"
            )

            b.metric(
                "Slowest API",
                f"{chart_df['response_time_seconds'].max():.2f}s"
            )

            c.metric(
                "P95 Response",
                f"{chart_df['response_time_seconds'].quantile(.95):.2f}s"
            )

        else:

            st.info("No response-time data available.")

    # ---------------- TAB 4 ----------------

    with tab4:

        st.subheader("📥 Download Reports")

        files = st.session_state.get("files")

        if files:

            c1, c2 = st.columns(2)

            with c1:

                with open(files["excel"], "rb") as file:

                    st.download_button(
                        "⬇ Download Excel Report",
                        file,
                        file_name="API_Performance_Report.xlsx",
                        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                        use_container_width=True
                    )

            with c2:

                with open(files["html"], "rb") as file:

                    st.download_button(
                        "⬇ Download HTML Report",
                        file,
                        file_name="API_Performance_Report.html",
                        mime="text/html",
                        use_container_width=True
                    )

        else:

            st.warning("Reports are not available.")


# ---------------- FOOTER ----------------

st.divider()

st.caption(
    "API Performance Lab | Critical Threshold: 120 Seconds | "
    "Use only authorized API endpoints."
)

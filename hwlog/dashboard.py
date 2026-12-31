"""Optional local Streamlit interface for analyzing user-selected logs."""

import csv
from pathlib import Path
from tempfile import TemporaryDirectory

import streamlit as st

from hwlog.analyzer import DEFAULT, analyze, compile_rules
from hwlog.reporting import write_reports

MAX_FILE_BYTES = 20 * 1024 * 1024


def render() -> None:
    st.set_page_config(page_title="Hardware Log Analyzer", layout="wide")
    st.title("Hardware Log Analyzer")
    st.caption("Hardware validation evidence | Keyword-based triage")
    with st.form("analyzer"):
        uploads = st.file_uploader(
            "Test logs",
            ["log", "txt", "csv"],
            accept_multiple_files=True,
            help="Up to 5 files of 20 MiB each. Use a local instance for internal logs.",
        )
        synthetic = st.checkbox("Label these inputs as synthetic")
        query = st.text_input("Filter by message, code or category")
        severity = st.selectbox(
            "Severity", ["", "INFO", "WARNING", "ERROR", "CRITICAL", "UNKNOWN"]
        )
        submitted = st.form_submit_button("Analyze logs")
    if submitted:
        st.session_state.pop("result", None)
        if not 1 <= len(uploads) <= 5 or any(
            item.size > MAX_FILE_BYTES for item in uploads
        ):
            st.error("Select 1–5 supported files, each at most 20 MiB.")
            return
        try:
            with TemporaryDirectory() as tmp:
                root = Path(tmp)
                paths = []
                for i, item in enumerate(uploads):
                    source = root / str(i) / Path(item.name).name
                    source.parent.mkdir()
                    source.write_bytes(item.getbuffer())
                    paths.append(source)
                result = analyze(paths, compile_rules(DEFAULT), 1000, severity, query)
                result["source_mode"] = "synthetic" if synthetic else "user-supplied"
                result["note"] = (
                    f"Source: {result['source_mode']}. Categories are triage leads."
                )
                write_reports(
                    root,
                    "Hardware Log Analyzer",
                    result,
                    [
                        "source",
                        "line",
                        "timestamp",
                        "severity",
                        "code",
                        "category",
                        "message",
                    ],
                    result["rows"],
                )
                st.session_state["result"] = (
                    result,
                    {
                        name: (root / name).read_bytes()
                        for name in ("report.csv", "report.json", "index.html")
                    },
                )
        except (OSError, ValueError, csv.Error) as exc:
            st.error(f"Analysis failed: {exc}")
            return
    if "result" in st.session_state:
        result, reports = st.session_state["result"]
        counts = result["summary"]["severity"]
        st.caption(result["note"])
        for area, (label, value) in zip(
            st.columns(3),
            [
                ("Events", result["summary"]["events"]),
                (
                    "Errors and critical events",
                    counts.get("ERROR", 0) + counts.get("CRITICAL", 0),
                ),
                ("Detail rows", result["summary"]["detail_rows"]),
            ],
            strict=True,
        ):
            area.metric(label, value)
        st.dataframe(result["rows"], width="stretch")
        for name, mime in {
            "report.csv": "text/csv",
            "report.json": "application/json",
            "index.html": "text/html",
        }.items():
            st.download_button(
                f"Download {name}", reports[name], file_name=name, mime=mime
            )


if __name__ == "__main__":
    render()

import json
from pathlib import Path

import pytest

from hwlog.analyzer import DEFAULT, analyze, compile_rules, day, entries
from hwlog.cli import main


def test_demo_aggregate():
    result = analyze(
        [Path("examples/platform.log"), Path("examples/bench.csv")],
        compile_rules(DEFAULT),
        4,
        "",
        "",
    )
    assert result["summary"]["events"] == 14
    assert result["summary"]["severity"] == {
        "INFO": 4,
        "WARNING": 3,
        "ERROR": 5,
        "CRITICAL": 1,
        "UNKNOWN": 1,
    }
    assert result["summary"]["categories"]["Memory"] == 3
    assert result["summary"]["top_repeat_signatures"][0][-1] == 2
    assert len(result["rows"]) == 4


def test_filter_and_rules(tmp_path):
    rules = tmp_path / "rules.json"
    rules.write_text('{"Marker":["NVMe"]}')
    assert (
        main(
            [
                "examples/bench.csv",
                "--rules",
                str(rules),
                "--query",
                "MARKER",
                "--severity",
                "ERROR",
                "--out",
                str(tmp_path),
            ]
        )
        == 0
    )
    data = json.loads((tmp_path / "report.json").read_text())
    assert data["summary"]["events"] == 1
    assert data["rows"][0]["code"] == "DISK-1"


def test_report_escapes_and_csv_neutralizes(tmp_path):
    log = tmp_path / "input.log"
    log.write_bytes(b"ERROR [X] <img src=x>\nINFO =SUM(1)\xff\n")
    assert main([str(log), "--out", str(tmp_path)]) == 0
    assert "&lt;img src=x&gt;" in (tmp_path / "index.html").read_text()
    assert "'=SUM(1)" in (tmp_path / "report.csv").read_text()
    assert "\ufffd" in (tmp_path / "report.json").read_text()


def test_multiline_csv(tmp_path):
    log = tmp_path / "input.csv"
    log.write_text('severity,message\nDEBUG,"DIMM\nSlot 1"\n')
    entry = list(entries(log, compile_rules(DEFAULT)))[0]
    assert (entry.line, entry.severity, entry.category) == (3, "INFO", "Memory")


@pytest.mark.parametrize("value", [{}, [], {"Key": []}, {"Key": 1}])
def test_bad_rules(value):
    with pytest.raises(ValueError):
        compile_rules(value)


def test_input_errors(tmp_path):
    log = tmp_path / "bad.csv"
    log.write_text("foo,bar\n1,2\n")
    assert main([str(log)]) == 2
    assert main(["missing.log"]) == 2
    log.write_text('message\n"unterminated')
    assert main([str(log)]) == 2


def test_empty_and_large_inputs(tmp_path):
    log = tmp_path / "many.log"
    log.write_text("")
    assert analyze([log], compile_rules(DEFAULT), 3, "", "")["summary"]["events"] == 0
    log.write_text(
        "".join(f"ERROR [CODE] distinct message {i}\n" for i in range(12_000))
    )
    result = analyze([log], compile_rules(DEFAULT), 3, "", "")
    assert result["summary"]["events"] == 12_000
    assert result["summary"]["uncounted_signature_events"] == 7_000
    assert len(result["rows"]) == 3


def test_invalid_limits_and_dates():
    with pytest.raises(SystemExit):
        main(["unused", "--limit", "-1"])
    assert day("2026-19-77T09:00:00Z") == "Undated"

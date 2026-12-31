from pathlib import Path

import pytest

pytest.importorskip("streamlit")


def test_streamlit_entrypoint():
    from streamlit.testing.v1 import AppTest

    page = AppTest.from_file(Path("hwlog/dashboard.py").resolve()).run()
    assert not page.exception
    assert page.title[0].value == "Hardware Log Analyzer"
    page.button[0].click().run()
    assert "Select 1–5" in page.error[0].value

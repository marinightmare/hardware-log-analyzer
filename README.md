# Hardware Log Analyzer

A Python tool for triaging platform validation logs across DRAM/ECC, PCIe, firmware, storage, power and thermal events. Part of David Chu's hardware validation portfolio. AI-assisted development.

- [English hiring brief](docs/Hardware_Log_Analyzer_Portfolio.pdf)
- [Engineering guide](docs/engineering.md) · [Test evidence](docs/test-results.md)
- [繁體中文操作與面試指南](README.zh-TW.md) · [LinkedIn copy](docs/linkedin.md)
- [Synthetic example report](reports/demo/index.html) · [CSV evidence](reports/demo/report.csv)

## Reproduce the demo

Python 3.11+. Run from the repository root.

```bash
python -m pip install .
hwlog examples/platform.log examples/bench.csv --synthetic --out out/log-demo
```

Open `out/log-demo/index.html` in a browser. Use its filter to narrow the detail table. The CLI can filter before aggregating with `--severity ERROR --query pcie`.

For an optional browser-based file upload workflow, install `python -m pip install '.[web]'`, then run `python -m streamlit run hwlog/dashboard.py --server.address 127.0.0.1`. The portable HTML dashboard works offline and uses no external assets.

## Input and behavior

Text records accept an optional ISO timestamp, severity and bracketed error code. CSV accepts a required `message` header and optional `timestamp,severity,code`. A malformed CSV produces exit code 2. Invalid UTF-8 bytes display as replacement characters. Unknown severities are visible. DEBUG maps to INFO, and WARN maps to WARNING. An empty text file produces a zero-event report.

Pass `--rules examples/rules.json` to replace the built-in ordered rules with trusted, locally authored regular expressions or literal keyword arrays. The first match wins. CSV and JSON are suitable for further analysis. Daily counts use the date in the source timestamp. Detail rows retain input order and default to 1,000, while aggregate totals reflect all matching records. The top-repeat ranking considers up to 5,000 distinct warning/error/critical signatures and exposes overflow.

Categories are triage leads. Validate a suspected hardware cause against platform configuration, measurements and reproduction. Review user-supplied logs and outputs before external sharing.

## Development

```bash
python -m pip install '.[dev,web]'
python -m ruff check .
python -m pytest --cov=hwlog
```

Fixtures under `examples/` are synthetic. Code is licensed under MIT.

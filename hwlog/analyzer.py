"""Stream hardware logs and classify entries with ordered, editable rules."""

import csv
import re
from collections import Counter
from collections.abc import Iterator
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path

PATTERN = re.compile(
    r"^(?:(?P<timestamp>\d{4}-\d\d-\d\d[T ]\d\d:\d\d:\d\d"
    r"(?:[.,]\d+)?(?:Z|[+-]\d\d:\d\d)?)\s+)?"
    r"(?:(?P<severity>CRITICAL|ERROR|WARNING|WARN|INFO|DEBUG)\b[ :\t]+)?"
    r"(?:\[(?P<code>[A-Za-z0-9_.:-]+)\]\s*)?(?P<message>.*)$",
    re.I,
)
LEVELS = {"CRITICAL", "ERROR", "WARNING", "WARN", "INFO", "DEBUG"}
DEFAULT = {
    "Memory": r"\b(dram|ddr[345]|ecc|dimm|edac|memory)\b",
    "PCIe": r"\b(pcie|aer|link retrain)\b",
    "Firmware": r"\b(bios|uefi|firmware)\b",
    "Thermal": r"\b(thermal|temperature|overheat)\b",
    "Storage": r"\b(nvme|smart|storage|disk|ssd)\b",
    "Power": r"\b(psu|undervoltage|power)\b",
    "CPU": r"\b(cpu|mce|machine check)\b",
}


@dataclass(frozen=True)
class Entry:
    source: str
    line: int
    timestamp: str
    severity: str
    code: str
    category: str
    message: str


def compile_rules(raw: dict) -> dict[str, re.Pattern]:
    """Load a mapping of category labels to regex strings or literal keywords."""
    if not isinstance(raw, dict) or not raw:
        raise ValueError("Rules must be a non-empty JSON object")
    result = {}
    for category, value in raw.items():
        if (
            isinstance(value, list)
            and value
            and all(isinstance(x, str) and x for x in value)
        ):
            expression = "|".join(map(re.escape, value))
        elif isinstance(value, str) and value:
            expression = value
        else:
            raise ValueError(f"Invalid rule for {category}")
        result[category] = re.compile(expression, re.I)
    return result


def entries(path: Path, rules: dict[str, re.Pattern]) -> Iterator[Entry]:
    with path.open(encoding="utf-8-sig", errors="replace", newline="") as stream:
        if path.suffix.lower() == ".csv":
            reader = csv.DictReader(stream, strict=True)
            if not reader.fieldnames or "message" not in reader.fieldnames:
                raise ValueError(f"{path.name}: CSV requires a message column")
            records = ((reader.line_num, row) for row in reader)
        else:
            records = (
                (number, PATTERN.fullmatch(line.rstrip("\r\n")).groupdict())
                for number, line in enumerate(stream, 1)
                if line.strip()
            )
        for number, record in records:
            message = record.get("message") or ""
            code = record.get("code") or ""
            severity = (record.get("severity") or "").upper()
            severity = {"WARN": "WARNING", "DEBUG": "INFO"}.get(severity, severity)
            category = next(
                (
                    label
                    for label, regex in rules.items()
                    if regex.search(f"{code} {message}")
                ),
                "Unclassified",
            )
            yield Entry(
                path.name,
                number,
                record.get("timestamp") or "",
                severity if severity in LEVELS else "UNKNOWN",
                code,
                category,
                message,
            )


def day(timestamp: str) -> str:
    try:
        return (
            datetime.fromisoformat(timestamp.replace("Z", "+00:00")).date().isoformat()
        )
    except ValueError:
        return "Undated"


def analyze(
    paths: list[Path], rules: dict, limit: int, severity: str, query: str
) -> dict:
    """Count all matching events, retaining a bounded number of detail rows and signatures."""
    counts: Counter = Counter()
    categories: Counter = Counter()
    dates: Counter = Counter()
    signatures: Counter = Counter()
    retained = []
    overflow = 0
    for path in paths:
        for entry in entries(path, rules):
            if severity and entry.severity != severity:
                continue
            if (
                query.casefold()
                not in f"{entry.message} {entry.code} {entry.category}".casefold()
            ):
                continue
            counts[entry.severity] += 1
            categories[entry.category] += 1
            dates[day(entry.timestamp)] += 1
            if entry.severity in {"WARNING", "ERROR", "CRITICAL"}:
                signature = (
                    entry.category,
                    entry.code or "No code",
                    entry.message.casefold(),
                )
                if signature in signatures or len(signatures) < 5000:
                    signatures[signature] += 1
                else:
                    overflow += 1
            if len(retained) < limit:
                retained.append(asdict(entry))
    return {
        "summary": {
            "events": counts.total(),
            "detail_rows": len(retained),
            "severity": dict(counts),
            "categories": dict(categories),
            "events_by_source_date": dict(sorted(dates.items())),
            "top_repeat_signatures": [
                [category, code, message, count]
                for (category, code, message), count in signatures.most_common(10)
            ],
            "uncounted_signature_events": overflow,
        },
        "rows": retained,
    }

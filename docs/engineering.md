# Engineering guide

## Data flow

Text/CSV → normalized evidence → ordered category rules → counters and bounded detail → HTML/CSV/JSON. CLI configuration uses literal keyword arrays or trusted regex strings. The optional Streamlit form invokes the same parser and exports.

## Verification plan

Assert exact fixture counts, multiline CSV parsing, filter behavior, malformed-input exit codes, encoding replacement, formula escaping and capped retention. The synthetic 12,000-event test exercises bounded detail and signature counting. Reports display occurrence and category evidence. Analysts decide whether an item calls for an A/B swap, waveform capture or firmware reproduction.

## Review boundaries

The parser uses a documented line format and interprets date at the source. Raw log text is exported by design, so keep internal logs local and review before sharing. Very long individual records and untrusted regular expressions are outside the performance verification.

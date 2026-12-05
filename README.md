# qof-test-check

Offline arithmetic checker for synthetic Form 8996 Qualified Opportunity Fund 90% asset test, penalty, and improvement schedules.

[![Checks](https://github.com/bde-labs/qof-test-check/actions/workflows/checks.yml/badge.svg)](https://github.com/bde-labs/qof-test-check/actions/workflows/checks.yml) ![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-blue) ![Zero Dependencies](https://img.shields.io/badge/dependencies-none-brightgreen) ![MIT License](https://img.shields.io/badge/license-MIT-green)

## Quickstart

Run directly with `uvx` or install with `pipx` (Python 3.9+, zero dependencies):

```sh
# Run without installing
uvx --from git+https://github.com/bde-labs/qof-test-check qof-test-check path/to/schedule.json

# Or install as a CLI command
pipx install git+https://github.com/bde-labs/qof-test-check
qof-test-check --json path/to/schedule.json

# Or clone the repository and run on a bundled sample
git clone https://github.com/bde-labs/qof-test-check.git && cd qof-test-check
python3 -B -m qof_test_check samples/valid.json
```

The bundled synthetic sample exits 0:

```
samples/valid.json standard warning: line 14 is 0.90 after two-place rounding but the unrounded average is 0.8925, below 0.90
samples/valid.json improvement warning: bldg-b: boundary: additions 2000000.00 equal the threshold 2000000.00; the statute says exceed, the regulation example treats equal as met
samples/valid.json summary info: line9=0.93 line12=0.86 line14=0.90 meets=true penalty=0.00
```

## Overview

This offline tool checks arithmetic against Form 8996 and regulations only. It is not tax advice and does not test whether property qualifies. All included schedules are synthetic.

## What it checks

It checks the first-year testing window, the 90% asset test, eligible contribution exclusions, a monthly penalty estimate, and substantial improvement. The relevant authorities are 26 U.S.C. 1400Z-2(d)(1), (d)(2)(D)(ii) as amended effective July 4, 2025, (f)(1), and (f)(3); Treas. Reg. 1.1400Z2(d)-1, 1.1400Z2(d)-2(b)(4), and 1.1400Z2(f)-1; Form 8996 Rev. 12-2021 and Instructions Rev. 12-2024.

| Rule | Citation | Source version | Date read |
| --- | --- | --- | --- |
| Window | 26 U.S.C. 1400Z-2(d)(1); Treas. Reg. 1.1400Z2(d)-1 | statute as amended by Pub. L. 119-21; eCFR as of 2026-11-30; Instructions Rev. 12-2024 | 2026-12-01 |
| Rounding | Form 8996 lines 9, 12, 14 | Form 8996 Rev. 12-2021; Instructions Rev. 12-2024 | 2026-12-01 |
| Exclusion | Treas. Reg. 1.1400Z2(d)-1 | eCFR as of 2026-11-30 | 2026-12-01 |
| Penalty | 26 U.S.C. 1400Z-2(f)(1), (f)(3); Treas. Reg. 1.1400Z2(f)-1 | statute as amended by Pub. L. 119-21; eCFR as of 2026-11-30; Instructions Rev. 12-2024 | 2026-12-01 |
| Improvement | 26 U.S.C. 1400Z-2(d)(2)(D)(ii); Treas. Reg. 1.1400Z2(d)-2(b)(4) | statute as amended by Pub. L. 119-21; eCFR as of 2026-11-30 | 2026-12-01 |

`line9`, `line12`, and `line14` map to lines 9, 12, and 14 of Form 8996 Rev. 12-2021. The draft Rev. 12-2026 form renumbers them 16, 21, and 23. Line 14 rounding half up is this tool's reading of “a decimal to two places.” The boundary warning names both readings of the improvement threshold.

## Input format

Supply one JSON object per file. Amounts and rates are decimal strings, dates use ISO format, and months use `YYYY-MM`. Each object must have exactly the keys shown. Tests include the year-end date and, when applicable, the first six-month date. The stated improvement keys must match the improvement IDs. Here is a complete example:

```json
{
  "tax_year": {
    "start": "2026-01-01",
    "end": "2026-12-31"
  },
  "first_qof_month": "2026-04",
  "valuation_method": "afs",
  "tests": [
    {
      "date": "2026-09-30",
      "total_assets": "10000000.00",
      "qozp": "7400000.00",
      "excluded_contributions": [
        {
          "amount": "2000000.00",
          "received": "2026-06-15",
          "cash_held_from": "2026-06-22"
        }
      ]
    },
    {
      "date": "2026-12-31",
      "total_assets": "100000.00",
      "qozp": "86000.00",
      "excluded_contributions": []
    }
  ],
  "months": [],
  "reasonable_cause": false,
  "improvements": [
    {
      "id": "bldg-a",
      "start_basis_building": "4000000.00",
      "additions": "4000001.00",
      "rural_zone": false,
      "period_start": "2026-01-15",
      "period_end": "2028-07-15"
    },
    {
      "id": "bldg-b",
      "start_basis_building": "4000000.00",
      "additions": "2000000.00",
      "rural_zone": true,
      "period_start": "2026-02-01",
      "period_end": "2028-06-30"
    }
  ],
  "holidays": [],
  "stated": {
    "first_test_date": "2026-09-30",
    "line9": "0.93",
    "line12": "0.86",
    "line14": "0.90",
    "meets": true,
    "penalty": "0.00",
    "improvement": {
      "bldg-a": true,
      "bldg-b": true
    }
  }
}
```

## Output and exit codes

Run `python3 -B -m qof_test_check [--json] FILE...` from the project root. Text output has one finding per line; `--json` emits one JSON array. Input errors go to stderr and do not prevent later files from being processed. Exit status is 2 for any input error, 1 for an error finding, and 0 otherwise. Run `bash check` to execute the offline tests.

## Limits

The user declares `rural_zone`; the tool applies the 50% threshold whenever it is true. The rural rule is effective July 4, 2025, but the tool does not check dates against it. An exclusion claim implies cash was received in exchange for fund stock or a partnership interest; the tool does not check that condition. Only listed `holidays` are skipped. Monthly rows must already leave out excluded contributions, and the underpayment rate is an input. A failing fund with no `months` rows gets an expected penalty of 0.00. Reasonable cause is reported but does not change the compared figure.

## Contributing

Bug reports, edge cases, and pull requests are welcome via [GitHub Issues](https://github.com/bde-labs/qof-test-check/issues) and [Discussions](https://github.com/bde-labs/qof-test-check/discussions). Run `bash check` before submitting changes.

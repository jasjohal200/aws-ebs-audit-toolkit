# AWS EBS Audit Toolkit

> **Project contributors:** Jas Johal (@jasjohal200) and Earlier Contributor (@earlier-contributor). **Original repository:** [earlier-contributor/coding-clinic-problem-3-ebs-audit](https://github.com/earlier-contributor/coding-clinic-problem-3-ebs-audit).

A read-only Python tool that finds old, unattached Amazon EBS volumes across
AWS accounts, estimates what they cost each month, and produces a report a
support or cloud operations engineer can triage. It **never deletes
anything**. The optional deletion plan is only a review list for a later,
separately approved process.

> **Repository notes:** Earlier commit history is preserved in this repository.
> This portfolio copy includes this README, a grouped
> cost summary (by account, region and volume type) and CSV export in
> `ebs_audit.py`, unit tests for both, CI coverage for the CSV path, and a
> [troubleshooting guide](docs/TROUBLESHOOTING.md), alongside the earlier
> audit logic and live-mode collection.

## What it does

- Finds EBS volumes in the `available` (unattached) state that are older
  than a threshold you set (default 30 days)
- Estimates monthly cost as size in GiB times a configurable rate, and
  labels it clearly as an estimate, since real AWS pricing varies by volume
  type and region
- Writes a JSON report with a grouped summary: totals by account, by region
  and by volume type, plus the largest volumes, so the biggest savings are
  easy to spot first
- Can also write the same rows as CSV, sorted by estimated cost descending,
  for sorting and sharing in a spreadsheet
- In live mode, lists active AWS Organizations accounts and assumes a
  read-only `EbsAuditRole` in each account with STS, then queries EC2
- Runs fully offline against a synthetic fixture, so the logic can be tested
  and demoed with no AWS account and no credentials

## Architecture

```mermaid
flowchart LR
  Fixture[fixtures/volumes.json] --> Tool[ebs_audit.py]
  Org[AWS Organizations] --> Accounts[Active accounts]
  Accounts --> STS[Assume read-only EbsAuditRole]
  STS --> EC2[EC2 describe_volumes]
  EC2 --> Tool
  Tool --> Filter[Available + older than threshold]
  Filter --> JSON[JSON report + summary]
  Filter --> CSV[CSV export]
  Filter --> Plan[Optional deletion review list]
```

| Path | Purpose |
| --- | --- |
| `ebs_audit.py` | Offline fixture mode, live Organizations/STS/EC2 collection, report, summary, CSV and deletion-plan output |
| `fixtures/volumes.json` | Synthetic AWS-shaped data: two old unattached volumes, one attached volume that must be excluded |
| `tests/test_ebs_audit.py` | Original test: filtering and cost totals |
| `tests/test_report_summary.py` | Adapted tests: grouped summary and CSV ordering |
| `DESIGN.md` | Original design notes, safety boundary and limits |
| `docs/TROUBLESHOOTING.md` | Common errors and what to check |

## Run it locally (no AWS needed)

Prerequisites: Python 3.12. No third-party packages for fixture mode.

```bash
python3 ebs_audit.py --fixture fixtures/volumes.json \
  --older-than-days 30 --output ebs-report.json \
  --csv ebs-report.csv --deletion-plan deletion-plan.json
python3 -m unittest discover -s tests -v
```

Expected output: `FOUND 2 old unattached volumes` and
`ESTIMATED MONTHLY COST: $12.00` at the example rate of $0.08 per GiB-month.
The attached volume in the fixture is excluded, and the CSV lists the
100 GiB volume before the 50 GiB one.

Useful options: `--older-than-days`, `--rate` (USD per GiB-month),
`--output`, `--csv`, `--deletion-plan`.

## Live mode

Prerequisites: `boto3`, credentials that can list Organizations accounts,
and a read-only `EbsAuditRole` in each member account with the minimum EC2
describe permissions.

```bash
pip install boto3
python3 ebs_audit.py --live --region us-east-1 --role-name EbsAuditRole \
  --output ebs-report.json --csv ebs-report.csv
```

Live mode only reads. Review the report, confirm owners and snapshots with
the account teams, and delete through your normal change process, not from
this tool.

## Skills demonstrated

- **Cloud support / IT operations:** AWS Organizations, STS cross-account
  roles, EC2/EBS inventory, cost awareness, read-only least-privilege design
- **Application / technical support:** clear CLI errors, deterministic
  offline reproduction with fixtures, report formats people can act on
- **Junior DevOps:** Python standard-library tooling, unit tests, GitHub
  Actions CI, safe automation boundaries (report first, delete never)

## Troubleshooting

See [`docs/TROUBLESHOOTING.md`](docs/TROUBLESHOOTING.md): fixture errors,
empty reports, live-mode permission failures, and why the cost number is an
estimate.

## Notes and limits

- The cost figure uses a flat per-GiB rate. Confirm volume-type and region
  pricing before quoting savings.
- Age is based on volume creation time. A recently detached old volume can
  appear immediately, so always confirm with the owner before cleanup.
- All account IDs and volumes in the fixture are synthetic.

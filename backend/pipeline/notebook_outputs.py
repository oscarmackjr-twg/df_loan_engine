"""Notebook replacement output generation."""

from __future__ import annotations

import csv
from io import StringIO
from typing import Iterable

from backend.models import LoanException, LoanFact
from backend.storage.base import StorageBackend


OUTPUT_FILES = {
    "purchase_tape": {
        "filename": "purchase_tape.csv",
        "description": "Loans eligible for purchase (disposition=to_purchase)",
        "filter": lambda facts: [f for f in facts if f.disposition == "to_purchase"],
    },
    "projected_tape": {
        "filename": "projected_tape.csv",
        "description": "Projected loans not yet priced (disposition=projected)",
        "filter": lambda facts: [f for f in facts if f.disposition == "projected"],
    },
    "rejection_report": {
        "filename": "rejection_report.csv",
        "description": "Rejected loans with exception details (disposition=rejected)",
        "filter": lambda facts: [f for f in facts if f.disposition == "rejected"],
    },
    "exception_summary": {
        "filename": "exception_summary.csv",
        "description": "All exceptions grouped by type and severity",
        "source": "exceptions",
    },
}


LOAN_COLUMNS = [
    "seller_loan_number",
    "loan_amount",
    "note_rate",
    "ltv_ratio",
    "dti_ratio",
    "credit_score",
    "property_type",
    "occupancy_status",
    "loan_purpose",
    "purchase_price",
    "appraisal_value",
    "disposition",
    "pricing_spread",
    "final_price",
]


def _loan_row(fact: LoanFact) -> dict:
    data = dict(fact.loan_data or {})
    row = {col: data.get(col) for col in LOAN_COLUMNS}
    row["seller_loan_number"] = fact.seller_loan_number
    row["disposition"] = fact.disposition
    return row


def _write_csv(rows: Iterable[dict], fieldnames: list[str]) -> bytes:
    buffer = StringIO()
    writer = csv.DictWriter(buffer, fieldnames=fieldnames)
    writer.writeheader()
    for row in rows:
        writer.writerow(row)
    return buffer.getvalue().encode("utf-8")


async def generate_outputs(
    run_id: str,
    facts: list[LoanFact],
    exceptions: list[LoanException],
    storage: StorageBackend,
) -> None:
    exceptions_by_loan: dict[str, list[LoanException]] = {}
    for exc in exceptions:
        exceptions_by_loan.setdefault(exc.seller_loan_number, []).append(exc)

    purchase_rows = [_loan_row(fact) for fact in OUTPUT_FILES["purchase_tape"]["filter"](facts)]
    projected_rows = [_loan_row(fact) for fact in OUTPUT_FILES["projected_tape"]["filter"](facts)]

    rejection_rows: list[dict] = []
    for fact in OUTPUT_FILES["rejection_report"]["filter"](facts):
        loan_row = _loan_row(fact)
        loan_excs = exceptions_by_loan.get(fact.seller_loan_number, [])
        if not loan_excs:
            rejection_rows.append(
                {
                    **loan_row,
                    "exception_type": None,
                    "severity": None,
                    "message": None,
                    "rejection_criteria": None,
                }
            )
        else:
            for exc in loan_excs:
                rejection_rows.append(
                    {
                        **loan_row,
                        "exception_type": exc.exception_type,
                        "severity": exc.severity,
                        "message": exc.message,
                        "rejection_criteria": exc.rejection_criteria,
                    }
                )

    summary_rows: list[dict] = []
    summary_key: dict[tuple[str, str, str | None], dict] = {}
    for exc in exceptions:
        key = (exc.exception_type, exc.severity, exc.rejection_criteria)
        if key not in summary_key:
            summary_key[key] = {
                "exception_type": exc.exception_type,
                "exception_category": exc.exception_category,
                "severity": exc.severity,
                "count": 0,
                "rejection_criteria": exc.rejection_criteria,
                "sample_message": exc.message,
            }
        summary_key[key]["count"] += 1
    summary_rows = list(summary_key.values())

    output_payloads = [
        (OUTPUT_FILES["purchase_tape"]["filename"], purchase_rows, LOAN_COLUMNS),
        (OUTPUT_FILES["projected_tape"]["filename"], projected_rows, LOAN_COLUMNS),
        (
            OUTPUT_FILES["rejection_report"]["filename"],
            rejection_rows,
            LOAN_COLUMNS + ["exception_type", "severity", "message", "rejection_criteria"],
        ),
        (
            OUTPUT_FILES["exception_summary"]["filename"],
            summary_rows,
            ["exception_type", "exception_category", "severity", "count", "rejection_criteria", "sample_message"],
        ),
    ]

    for filename, rows, columns in output_payloads:
        content = _write_csv(rows, columns)
        await storage.upload(run_id, filename, content, area="outputs")

"""Eligibility rules and checks for loan processing."""

from __future__ import annotations

from typing import Any


def _safe_lower(value: Any) -> str:
    if value is None:
        return ""
    return str(value).strip().lower()


ELIGIBILITY_RULES = [
    {
        "name": "loan_amount_range",
        "category": "credit",
        "severity": "hard",
        "rejection_criteria": "notebook.loan_amount_out_of_range",
        "check": lambda loan: 50_000 <= loan.get("loan_amount", 0) <= 5_000_000,
        "message": "Loan amount must be between $50,000 and $5,000,000",
    },
    {
        "name": "ltv_ratio",
        "category": "credit",
        "severity": "hard",
        "rejection_criteria": "notebook.ltv_exceeds_maximum",
        "check": lambda loan: loan.get("ltv_ratio", 100) <= 97.0,
        "message": "LTV ratio exceeds maximum of 97%",
    },
    {
        "name": "dti_ratio",
        "category": "credit",
        "severity": "hard",
        "rejection_criteria": "notebook.dti_exceeds_maximum",
        "check": lambda loan: loan.get("dti_ratio", 100) <= 50.0,
        "message": "DTI ratio exceeds maximum of 50%",
    },
    {
        "name": "credit_score",
        "category": "credit",
        "severity": "hard",
        "rejection_criteria": "notebook.credit_score_below_minimum",
        "check": lambda loan: loan.get("credit_score", 0) >= 620,
        "message": "Credit score below minimum of 620",
    },
    {
        "name": "property_type",
        "category": "collateral",
        "severity": "hard",
        "rejection_criteria": "notebook.ineligible_property_type",
        "check": lambda loan: _safe_lower(loan.get("property_type", "")) in [
            "sfr",
            "condo",
            "townhouse",
            "pud",
            "2-4 unit",
        ],
        "message": "Ineligible property type",
    },
    {
        "name": "occupancy_status",
        "category": "collateral",
        "severity": "hard",
        "rejection_criteria": "notebook.ineligible_occupancy",
        "check": lambda loan: _safe_lower(loan.get("occupancy_status", "")) in [
            "primary",
            "second home",
            "investment",
        ],
        "message": "Ineligible occupancy status",
    },
    {
        "name": "loan_purpose",
        "category": "compliance",
        "severity": "hard",
        "rejection_criteria": "notebook.ineligible_loan_purpose",
        "check": lambda loan: _safe_lower(loan.get("loan_purpose", "")) in [
            "purchase",
            "rate_term_refinance",
            "cash_out_refinance",
        ],
        "message": "Ineligible loan purpose",
    },
    {
        "name": "missing_purchase_price",
        "category": "data_quality",
        "severity": "soft",
        "rejection_criteria": "notebook.purchase_price_mismatch",
        "check": lambda loan: loan.get("purchase_price") is not None
        and loan.get("purchase_price", 0) > 0,
        "message": "Purchase price is missing or zero",
    },
    {
        "name": "missing_appraisal",
        "category": "data_quality",
        "severity": "soft",
        "rejection_criteria": "notebook.appraisal_missing",
        "check": lambda loan: loan.get("appraisal_value") is not None
        and loan.get("appraisal_value", 0) > 0,
        "message": "Appraisal value is missing or zero",
    },
    {
        "name": "note_rate_range",
        "category": "pricing",
        "severity": "soft",
        "rejection_criteria": "notebook.note_rate_out_of_range",
        "check": lambda loan: 1.0 <= loan.get("note_rate", 0) <= 15.0,
        "message": "Note rate outside acceptable range (1%-15%)",
    },
]


def run_eligibility_checks(loan: dict) -> tuple[bool, list[dict]]:
    exceptions: list[dict] = []
    all_passed = True
    seller_loan_number = loan.get("seller_loan_number") or "UNKNOWN"
    for rule in ELIGIBILITY_RULES:
        try:
            passed = bool(rule["check"](loan))
        except Exception:
            passed = False
        if not passed:
            exceptions.append(
                {
                    "exception_type": rule["name"],
                    "exception_category": rule["category"],
                    "severity": rule["severity"],
                    "message": rule["message"],
                    "rejection_criteria": rule["rejection_criteria"],
                    "seller_loan_number": seller_loan_number,
                }
            )
            if rule["severity"] == "hard":
                all_passed = False
    return all_passed, exceptions

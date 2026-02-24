import pytest

from backend.pipeline.eligibility import ELIGIBILITY_RULES, run_eligibility_checks


def base_loan() -> dict:
    return {
        "seller_loan_number": "ELIG-001",
        "loan_amount": 300000,
        "ltv_ratio": 80.0,
        "dti_ratio": 35.0,
        "credit_score": 720,
        "property_type": "sfr",
        "occupancy_status": "primary",
        "loan_purpose": "purchase",
        "purchase_price": 350000,
        "appraisal_value": 360000,
        "note_rate": 6.0,
    }


class TestRuleCatalog:
    def test_expected_rule_count(self):
        assert len(ELIGIBILITY_RULES) == 10

    def test_rules_have_required_keys(self):
        required = {"name", "category", "severity", "rejection_criteria", "check", "message"}
        for rule in ELIGIBILITY_RULES:
            assert required.issubset(rule.keys())


class TestLoanAmountRule:
    @pytest.mark.parametrize(
        ("amount", "expected"),
        [(300000, True), (49999, False), (5000001, False), (50000, True), (5000000, True), (0, False), (-1, False), (None, False)],
    )
    def test_values(self, amount, expected):
        loan = base_loan()
        loan["loan_amount"] = amount
        passed, _ = run_eligibility_checks(loan)
        assert passed is expected


class TestLTVRatioRule:
    @pytest.mark.parametrize(("ltv", "expected"), [(80.0, True), (97.0, True), (97.01, False), (0.0, True), (None, False)])
    def test_values(self, ltv, expected):
        loan = base_loan()
        loan["ltv_ratio"] = ltv
        passed, _ = run_eligibility_checks(loan)
        assert passed is expected


class TestDTIRatioRule:
    @pytest.mark.parametrize(("dti", "expected"), [(35.0, True), (50.0, True), (50.1, False), (None, False)])
    def test_values(self, dti, expected):
        loan = base_loan()
        loan["dti_ratio"] = dti
        passed, _ = run_eligibility_checks(loan)
        assert passed is expected


class TestCreditScoreRule:
    @pytest.mark.parametrize(("score", "expected"), [(700, True), (620, True), (619, False), (None, False)])
    def test_values(self, score, expected):
        loan = base_loan()
        loan["credit_score"] = score
        passed, _ = run_eligibility_checks(loan)
        assert passed is expected


class TestPropertyTypeRule:
    @pytest.mark.parametrize(
        ("property_type", "expected"),
        [
            ("sfr", True),
            ("condo", True),
            ("townhouse", True),
            ("pud", True),
            ("2-4 unit", True),
            ("SFR", True),
            ("boat", False),
            (None, False),
        ],
    )
    def test_values(self, property_type, expected):
        loan = base_loan()
        loan["property_type"] = property_type
        passed, _ = run_eligibility_checks(loan)
        assert passed is expected


class TestOccupancyRule:
    @pytest.mark.parametrize(
        ("occupancy", "expected"),
        [("primary", True), ("second home", True), ("investment", True), ("PRIMARY", True), ("invalid", False)],
    )
    def test_values(self, occupancy, expected):
        loan = base_loan()
        loan["occupancy_status"] = occupancy
        passed, _ = run_eligibility_checks(loan)
        assert passed is expected


class TestLoanPurposeRule:
    @pytest.mark.parametrize(
        ("purpose", "expected"),
        [("purchase", True), ("rate_term_refinance", True), ("cash_out_refinance", True), ("bridge", False)],
    )
    def test_values(self, purpose, expected):
        loan = base_loan()
        loan["loan_purpose"] = purpose
        passed, _ = run_eligibility_checks(loan)
        assert passed is expected


class TestSoftRules:
    @pytest.mark.parametrize(
        ("field", "value", "rule_name"),
        [
            ("purchase_price", None, "missing_purchase_price"),
            ("appraisal_value", 0, "missing_appraisal"),
            ("note_rate", 20.0, "note_rate_range"),
        ],
    )
    def test_soft_failures_do_not_reject(self, field, value, rule_name):
        loan = base_loan()
        loan[field] = value
        passed, exceptions = run_eligibility_checks(loan)
        assert passed is True
        assert any(e["exception_type"] == rule_name and e["severity"] == "soft" for e in exceptions)


class TestCombinedEligibility:
    def test_all_rules_pass(self):
        passed, exceptions = run_eligibility_checks(base_loan())
        assert passed is True
        assert exceptions == []

    def test_multiple_hard_failures(self):
        loan = base_loan()
        loan.update({"loan_amount": 10, "credit_score": 300, "property_type": "invalid"})
        passed, exceptions = run_eligibility_checks(loan)
        assert passed is False
        hard = [e for e in exceptions if e["severity"] == "hard"]
        assert len(hard) >= 3

    def test_mix_of_hard_and_soft(self):
        loan = base_loan()
        loan.update({"credit_score": 500, "note_rate": 30.0})
        passed, exceptions = run_eligibility_checks(loan)
        assert passed is False
        severities = {e["severity"] for e in exceptions}
        assert severities == {"hard", "soft"}

    def test_completely_empty_loan(self):
        passed, exceptions = run_eligibility_checks({})
        assert passed is False
        assert len(exceptions) >= 7

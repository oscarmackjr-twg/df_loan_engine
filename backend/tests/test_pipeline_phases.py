import pytest

from backend.models import LoanException, LoanFact
from backend.pipeline.phases import (
    phase_archive,
    phase_disposition,
    phase_eligibility,
    phase_ingest,
    phase_output,
    phase_pricing,
    phase_validate,
)


def sample_loan(valid=True, idx=1):
    loan = {
        "seller_loan_number": f"PH-{idx:03d}",
        "loan_amount": 250000,
        "ltv_ratio": 75,
        "dti_ratio": 35,
        "credit_score": 700,
        "property_type": "sfr",
        "occupancy_status": "primary",
        "loan_purpose": "purchase",
        "note_rate": 6.0,
        "purchase_price": 300000,
        "appraisal_value": 310000,
    }
    if not valid:
        loan.pop("credit_score")
    return loan


class TestPhaseIngest:
    @pytest.mark.asyncio
    async def test_ingest_csv_loans(self, temp_storage):
        content = (
            "seller_loan_number,loan_amount,ltv_ratio,dti_ratio,credit_score,property_type,occupancy_status,loan_purpose,note_rate,purchase_price,appraisal_value\n"
            "L1,200000,80,35,720,sfr,primary,purchase,6.5,250000,260000\n"
        ).encode()
        await temp_storage.upload("ingest", "loans.csv", content, area="inputs")
        loans, stats = await phase_ingest({"folder": "ingest"}, temp_storage)
        assert len(loans) == 1
        assert stats["total_loans"] == 1
        assert stats["total_balance"] == 200000


class TestPhaseValidate:
    @pytest.mark.asyncio
    async def test_valid_loans_pass(self):
        exceptions, rejected = await phase_validate([sample_loan()])
        assert exceptions == []
        assert rejected == set()

    @pytest.mark.asyncio
    async def test_missing_required_fields_flagged(self):
        exceptions, rejected = await phase_validate([sample_loan(valid=False)])
        assert len(exceptions) >= 1
        assert "PH-001" in rejected

    @pytest.mark.asyncio
    async def test_partially_valid_batch(self):
        exceptions, rejected = await phase_validate([sample_loan(), sample_loan(valid=False, idx=2)])
        assert any(e.seller_loan_number == "PH-002" for e in exceptions)
        assert "PH-002" in rejected


class TestPhaseEligibility:
    @pytest.mark.asyncio
    async def test_eligible_loans_pass(self):
        exceptions, rejected = await phase_eligibility([sample_loan()])
        assert exceptions == []
        assert rejected == set()

    @pytest.mark.asyncio
    async def test_ineligible_loans_flagged(self):
        loan = sample_loan()
        loan["credit_score"] = 500
        exceptions, rejected = await phase_eligibility([loan])
        assert any(e.exception_type == "credit_score" for e in exceptions)
        assert loan["seller_loan_number"] in rejected


class TestPhasePricing:
    @pytest.mark.asyncio
    async def test_eligible_loans_priced(self):
        loans = [sample_loan()]
        await phase_pricing(loans, irr_target=8.0, rejected=set())
        assert "pricing_spread" in loans[0]
        assert "final_price" in loans[0]

    @pytest.mark.asyncio
    async def test_ineligible_loans_not_priced(self):
        loans = [sample_loan()]
        await phase_pricing(loans, irr_target=8.0, rejected={"PH-001"})
        assert "pricing_spread" not in loans[0]


class TestPhaseDisposition:
    @pytest.mark.asyncio
    async def test_dispositions_created(self):
        loans = [sample_loan(), sample_loan(idx=2), sample_loan(idx=3)]
        loans[0]["pricing_spread"] = 1
        loans[0]["final_price"] = 99
        facts = await phase_disposition(loans, rejected={"PH-002"})
        by_id = {f.seller_loan_number: f.disposition for f in facts}
        assert by_id["PH-001"] == "to_purchase"
        assert by_id["PH-002"] == "rejected"
        assert by_id["PH-003"] == "projected"


class TestPhaseOutputAndArchive:
    @pytest.mark.asyncio
    async def test_output_files_created(self, temp_storage):
        facts = [
            LoanFact(run_id="", seller_loan_number="A1", disposition="to_purchase", loan_data={"loan_amount": 1}),
            LoanFact(run_id="", seller_loan_number="A2", disposition="projected", loan_data={"loan_amount": 2}),
            LoanFact(run_id="", seller_loan_number="A3", disposition="rejected", loan_data={"loan_amount": 3}),
        ]
        excs = [
            LoanException(
                run_id="",
                seller_loan_number="A3",
                exception_type="credit_score",
                exception_category="credit",
                severity="hard",
                message="bad",
                rejection_criteria="x",
            )
        ]
        await phase_output("phase-run", facts, excs, temp_storage)
        files = await temp_storage.list("phase-run", recursive=True, area="outputs")
        names = {f["name"] for f in files if f["type"] == "file"}
        assert {"purchase_tape.csv", "projected_tape.csv", "rejection_report.csv", "exception_summary.csv"}.issubset(names)

    @pytest.mark.asyncio
    async def test_archive_copies_input_and_output(self, temp_storage):
        await temp_storage.upload("inbox", "loan.csv", b"a,b\n1,2\n", area="inputs")
        await temp_storage.upload("arch-run", "purchase_tape.csv", b"x", area="outputs")
        await phase_archive("arch-run", "inbox", temp_storage)

        archived_input = await temp_storage.download("archive/arch-run/input/inbox/loan.csv", area="outputs")
        assert archived_input is not None

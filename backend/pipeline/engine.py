"""
Core pipeline execution engine.
Orchestrates the 7-phase pipeline from ingest to archive.
Designed to be called from the API route or scheduled jobs.
"""

from __future__ import annotations

import logging
import uuid
from datetime import datetime, timezone

from sqlalchemy.ext.asyncio import AsyncSession

from backend.models import LoanException, PipelineRun
from backend.pipeline.phases import (
    phase_archive,
    phase_disposition,
    phase_eligibility,
    phase_ingest,
    phase_output,
    phase_pricing,
    phase_validate,
)
from backend.storage.base import StorageBackend

logger = logging.getLogger(__name__)


async def execute_pipeline(
    run_config: dict,
    db: AsyncSession,
    storage: StorageBackend,
    current_user_id: int | None = None,
    sales_team_id: int | None = None,
) -> PipelineRun:
    """
    Execute the full loan processing pipeline.

    Args:
        run_config: Dict with keys: pdate, irr_target, folder
        db: Async database session
        storage: Storage backend (local or S3)
        current_user_id: ID of the user who triggered the run
        sales_team_id: Sales team to associate with this run

    Returns:
        PipelineRun record
    """
    run_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc)
    input_folder = (run_config.get("folder") or "").strip("/")
    run = PipelineRun(
        run_id=run_id,
        status="pending",
        sales_team_id=sales_team_id,
        total_loans=0,
        total_balance=0.0,
        exceptions_count=0,
        run_weekday=now.weekday(),
        run_weekday_name=now.strftime("%A"),
        pdate=run_config.get("pdate"),
        last_phase="pending",
        input_dir=f"inputs/{input_folder}" if input_folder else "inputs",
        output_dir=f"outputs/{run_id}",
        config_json=run_config,
        started_at=None,
        completed_at=None,
    )
    db.add(run)
    await db.commit()
    await db.refresh(run)

    run.status = "running"
    run.started_at = now
    await db.commit()

    phase_name = "ingest"
    try:
        loans, stats = await phase_ingest(run_config, storage)
        run.total_loans = stats.get("total_loans", 0)
        run.total_balance = stats.get("total_balance", 0.0)
        run.last_phase = phase_name
        await db.commit()

        phase_name = "validate"
        validation_excs, validation_rejected = await phase_validate(loans)
        for exc in validation_excs:
            exc.run_id = run_id
        db.add_all(validation_excs)
        run.last_phase = phase_name
        await db.commit()

        phase_name = "eligibility"
        eligibility_excs, eligibility_rejected = await phase_eligibility(loans)
        for exc in eligibility_excs:
            exc.run_id = run_id
        db.add_all(eligibility_excs)
        await db.commit()

        all_exceptions: list[LoanException] = [*validation_excs, *eligibility_excs]
        run.exceptions_count = len(all_exceptions)
        run.last_phase = phase_name
        await db.commit()

        rejected = set(validation_rejected) | set(eligibility_rejected)

        phase_name = "pricing"
        irr_target = float(run_config.get("irr_target") or 0.0)
        await phase_pricing(loans, irr_target, rejected)
        run.last_phase = phase_name
        await db.commit()

        phase_name = "disposition"
        facts = await phase_disposition(loans, rejected)
        for fact in facts:
            fact.run_id = run_id
        db.add_all(facts)
        await db.commit()
        run.last_phase = phase_name
        await db.commit()

        phase_name = "output"
        await phase_output(run_id, facts, all_exceptions, storage)
        run.last_phase = phase_name
        run.output_dir = f"outputs/{run_id}"
        await db.commit()

        phase_name = "archive"
        await phase_archive(run_id, input_folder, storage)
        run.last_phase = phase_name
        run.status = "completed"
        run.completed_at = datetime.now(timezone.utc)
        await db.commit()

        await db.refresh(run)
        return run
    except Exception:
        logger.exception("Pipeline run failed at phase %s", phase_name)
        run.status = "failed"
        run.last_phase = f"failed:{phase_name}"
        run.completed_at = datetime.now(timezone.utc)
        await db.commit()
        raise

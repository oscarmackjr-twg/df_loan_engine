import csv
from io import BytesIO, StringIO
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from openpyxl import Workbook
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.api.dependencies import get_db, get_storage
from backend.auth.security import admin_required, get_current_user
from backend.models import LoanException, LoanFact, PipelineRun, SalesTeam
from backend.pipeline.engine import execute_pipeline
from backend.pipeline.notebook_outputs import OUTPUT_FILES
from backend.schemas.api import (
    ConfigResponse,
    ExceptionResponse,
    LoanFactResponse,
    RunCreate,
    RunResponse,
    SalesTeamResponse,
    SummaryResponse,
)
from backend.storage.base import StorageBackend

router = APIRouter()


@router.post('/pipeline/run', response_model=RunResponse)
async def run_pipeline(
    payload: RunCreate,
    db: AsyncSession = Depends(get_db),
    storage: StorageBackend = Depends(get_storage),
    current_user=Depends(get_current_user),
):
    run_config = payload.model_dump()
    run = await execute_pipeline(
        run_config=run_config,
        db=db,
        storage=storage,
        current_user_id=current_user.id,
        sales_team_id=current_user.sales_team_id,
    )
    return run


def _enforce_run_scope(run: PipelineRun, current_user: Any) -> None:
    if current_user.role == "sales_team" and run.sales_team_id != current_user.sales_team_id:
        raise HTTPException(status_code=403, detail="Forbidden")


async def _fetch_run_or_404(run_id: str, db: AsyncSession) -> PipelineRun:
    run = (await db.execute(select(PipelineRun).where(PipelineRun.run_id == run_id))).scalar_one_or_none()
    if not run:
        raise HTTPException(status_code=404, detail="Run not found")
    return run


@router.get('/runs', response_model=list[RunResponse])
async def list_runs(
    skip: int = 0,
    limit: int = 25,
    status: str | None = None,
    run_weekday: int | None = None,
    sales_team_id: int | None = None,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    if sales_team_id is not None and current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")

    query = select(PipelineRun)
    if status:
        query = query.where(PipelineRun.status == status)
    if run_weekday is not None:
        query = query.where(PipelineRun.run_weekday == run_weekday)
    if current_user.role == 'sales_team' and current_user.sales_team_id:
        query = query.where(PipelineRun.sales_team_id == current_user.sales_team_id)
    if sales_team_id is not None:
        query = query.where(PipelineRun.sales_team_id == sales_team_id)
    query = query.order_by(PipelineRun.created_at.desc()).offset(skip).limit(limit)
    rows = (await db.execute(query)).scalars().all()
    return list(rows)


@router.get('/runs/{run_id}', response_model=RunResponse)
async def get_run(run_id: str, db: AsyncSession = Depends(get_db), current_user=Depends(get_current_user)):
    run = await _fetch_run_or_404(run_id, db)
    _enforce_run_scope(run, current_user)
    return run


@router.get('/runs/{run_id}/notebook-outputs')
async def list_notebook_outputs(
    run_id: str,
    db: AsyncSession = Depends(get_db),
    storage: StorageBackend = Depends(get_storage),
    current_user=Depends(get_current_user),
):
    run = await _fetch_run_or_404(run_id, db)
    _enforce_run_scope(run, current_user)
    files = await storage.list(run_id, recursive=False, area="outputs")
    outputs = []
    for key, config in OUTPUT_FILES.items():
        outputs.append(
            {
                "key": key,
                "filename": config["filename"],
                "description": config["description"],
                "path": f"{run_id}/{config['filename']}",
            }
        )
    return {"files": files, "outputs": outputs}


@router.get('/runs/{run_id}/notebook-outputs/{output_key}/download')
async def download_notebook_output(
    run_id: str,
    output_key: str,
    db: AsyncSession = Depends(get_db),
    storage: StorageBackend = Depends(get_storage),
    current_user=Depends(get_current_user),
):
    run = await _fetch_run_or_404(run_id, db)
    _enforce_run_scope(run, current_user)
    output = OUTPUT_FILES.get(output_key)
    if not output:
        raise HTTPException(status_code=404, detail="Output not found")
    file_path = f"{run_id}/{output['filename']}"
    data_stream = await storage.download(file_path, area="outputs")
    if data_stream is None:
        raise HTTPException(status_code=404, detail="Output not found")
    return StreamingResponse(
        data_stream,
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename={output['filename']}"},
    )


@router.get('/runs/{run_id}/archive')
async def get_run_archive(
    run_id: str,
    db: AsyncSession = Depends(get_db),
    storage: StorageBackend = Depends(get_storage),
    current_user=Depends(get_current_user),
):
    run = await _fetch_run_or_404(run_id, db)
    _enforce_run_scope(run, current_user)
    input_files = await storage.list(f"archive/{run_id}/input", recursive=True, area="outputs")
    output_files = await storage.list(f"archive/{run_id}/output", recursive=True, area="outputs")
    return {"input": input_files, "output": output_files}


@router.get('/runs/{run_id}/archive/download')
async def download_run_archive(
    run_id: str,
    path: str = Query(...),
    db: AsyncSession = Depends(get_db),
    storage: StorageBackend = Depends(get_storage),
    current_user=Depends(get_current_user),
):
    run = await _fetch_run_or_404(run_id, db)
    _enforce_run_scope(run, current_user)
    file_path = path.lstrip("/")
    data_stream = await storage.download(file_path, area="outputs")
    if data_stream is None:
        raise HTTPException(status_code=404, detail="File not found")
    filename = file_path.split("/")[-1]
    return StreamingResponse(
        data_stream,
        media_type="application/octet-stream",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )


@router.get('/summary/{run_id}', response_model=SummaryResponse)
async def get_summary(run_id: str, db: AsyncSession = Depends(get_db), current_user=Depends(get_current_user)):
    run = await _fetch_run_or_404(run_id, db)
    _enforce_run_scope(run, current_user)
    exc_type_counts = dict(
        (await db.execute(
            select(LoanException.exception_type, func.count())
            .where(LoanException.run_id == run_id)
            .group_by(LoanException.exception_type)
        )).all()
    )
    exc_severity_counts = dict(
        (await db.execute(
            select(LoanException.severity, func.count())
            .where(LoanException.run_id == run_id)
            .group_by(LoanException.severity)
        )).all()
    )
    rejected_count = (
        await db.execute(
            select(func.count())
            .where(LoanFact.run_id == run_id)
            .where(LoanFact.disposition == "rejected")
        )
    ).scalar_one()
    projected_count = (
        await db.execute(
            select(func.count())
            .where(LoanFact.run_id == run_id)
            .where(LoanFact.disposition == "projected")
        )
    ).scalar_one()
    to_purchase_count = (
        await db.execute(
            select(func.count())
            .where(LoanFact.run_id == run_id)
            .where(LoanFact.disposition == "to_purchase")
        )
    ).scalar_one()
    return SummaryResponse(
        run_id=run.run_id,
        total_loans=run.total_loans,
        total_balance=run.total_balance,
        exceptions_count=run.exceptions_count,
        eligibility_checks={
            'total_loans': run.total_loans,
            'eligible': to_purchase_count,
            'rejected': rejected_count,
            'projected': projected_count,
            'exceptions_by_type': exc_type_counts,
            'exceptions_by_severity': exc_severity_counts,
        },
    )


@router.get('/exceptions', response_model=list[ExceptionResponse])
async def list_exceptions(
    run_id: str | None = None,
    exception_type: str | None = None,
    severity: str | None = None,
    rejection_criteria: str | None = None,
    skip: int = 0,
    limit: int = 25,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    if run_id:
        run = await _fetch_run_or_404(run_id, db)
        _enforce_run_scope(run, current_user)

    query = select(LoanException)
    if run_id:
        query = query.where(LoanException.run_id == run_id)
    if exception_type:
        query = query.where(LoanException.exception_type == exception_type)
    if severity:
        query = query.where(LoanException.severity == severity)
    if rejection_criteria:
        query = query.where(LoanException.rejection_criteria == rejection_criteria)
    query = query.order_by(LoanException.id.desc()).offset(skip).limit(limit)
    rows = (await db.execute(query)).scalars().all()
    return list(rows)


@router.get('/exceptions/export')
async def export_exceptions(
    format: str = Query('csv', pattern='^(csv|xlsx)$'),
    run_id: str | None = None,
    exception_type: str | None = None,
    severity: str | None = None,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    if run_id:
        run = await _fetch_run_or_404(run_id, db)
        _enforce_run_scope(run, current_user)

    query = select(LoanException)
    if run_id:
        query = query.where(LoanException.run_id == run_id)
    if exception_type:
        query = query.where(LoanException.exception_type == exception_type)
    if severity:
        query = query.where(LoanException.severity == severity)
    exceptions = (await db.execute(query.order_by(LoanException.id.asc()))).scalars().all()

    headers = [
        "run_id",
        "seller_loan_number",
        "exception_type",
        "exception_category",
        "severity",
        "message",
        "rejection_criteria",
        "created_at",
    ]
    if format == "xlsx":
        workbook = Workbook()
        sheet = workbook.active
        sheet.append(headers)
        for exc in exceptions:
            sheet.append(
                [
                    exc.run_id,
                    exc.seller_loan_number,
                    exc.exception_type,
                    exc.exception_category,
                    exc.severity,
                    exc.message,
                    exc.rejection_criteria,
                    exc.created_at.isoformat() if exc.created_at else None,
                ]
            )
        stream = BytesIO()
        workbook.save(stream)
        stream.seek(0)
        return StreamingResponse(
            stream,
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={"Content-Disposition": "attachment; filename=exceptions.xlsx"},
        )

    buffer = StringIO()
    writer = csv.writer(buffer)
    writer.writerow(headers)
    for exc in exceptions:
        writer.writerow(
            [
                exc.run_id,
                exc.seller_loan_number,
                exc.exception_type,
                exc.exception_category,
                exc.severity,
                exc.message or "",
                exc.rejection_criteria or "",
                exc.created_at.isoformat() if exc.created_at else "",
            ]
        )
    body = buffer.getvalue().encode("utf-8")
    return StreamingResponse(
        BytesIO(body),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=exceptions.csv"},
    )


@router.get('/loans', response_model=list[LoanFactResponse])
async def list_loans(
    run_id: str = Query(...),
    disposition: str | None = None,
    skip: int = 0,
    limit: int | None = None,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    run = await _fetch_run_or_404(run_id, db)
    _enforce_run_scope(run, current_user)

    query = select(LoanFact).where(LoanFact.run_id == run_id)
    if disposition:
        query = query.where(LoanFact.disposition == disposition)
    query = query.order_by(LoanFact.id.asc()).offset(skip)
    if limit is not None:
        query = query.limit(limit)
    rows = (await db.execute(query)).scalars().all()
    return list(rows)


@router.get('/sales-teams', response_model=list[SalesTeamResponse])
async def list_sales_teams(
    db: AsyncSession = Depends(get_db),
    current_user=Depends(admin_required),
):
    rows = (await db.execute(select(SalesTeam).order_by(SalesTeam.name.asc()))).scalars().all()
    return list(rows)


@router.get('/config', response_model=ConfigResponse)
async def get_config(current_user=Depends(admin_required)):
    from backend.config import get_settings

    settings = get_settings()
    response = {"storage_type": settings.STORAGE_TYPE, "environment": settings.ENVIRONMENT}
    if settings.STORAGE_TYPE.lower() == "local":
        response["local_storage_path"] = settings.LOCAL_STORAGE_PATH
    if settings.STORAGE_TYPE.lower() == "s3":
        response["s3_bucket_name"] = settings.S3_BUCKET_NAME
    return response

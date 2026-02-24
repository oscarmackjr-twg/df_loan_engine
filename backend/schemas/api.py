from datetime import datetime

from pydantic import BaseModel, ConfigDict


class RunCreate(BaseModel):
    pdate: str | None = None
    irr_target: float = 8.05
    folder: str | None = None


class RunResponse(BaseModel):
    id: int
    run_id: str
    status: str
    sales_team_id: int | None
    total_loans: int
    total_balance: float
    exceptions_count: int
    run_weekday: int | None = None
    run_weekday_name: str | None = None
    pdate: str | None = None
    last_phase: str | None = None
    output_dir: str | None = None
    input_dir: str | None = None
    config_json: dict | None = None
    started_at: datetime | None = None
    completed_at: datetime | None = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ExceptionResponse(BaseModel):
    id: int
    run_id: str
    seller_loan_number: str
    exception_type: str
    exception_category: str
    severity: str
    message: str | None = None
    rejection_criteria: str | None = None

    model_config = ConfigDict(from_attributes=True)


class SummaryResponse(BaseModel):
    run_id: str
    total_loans: int
    total_balance: float
    exceptions_count: int
    eligibility_checks: dict


class LoanFactResponse(BaseModel):
    id: int
    run_id: str
    seller_loan_number: str
    disposition: str
    loan_data: dict
    created_at: datetime | None = None

    model_config = ConfigDict(from_attributes=True)


class SalesTeamResponse(BaseModel):
    id: int
    name: str

    model_config = ConfigDict(from_attributes=True)


class ConfigResponse(BaseModel):
    storage_type: str
    environment: str
    local_storage_path: str | None = None
    s3_bucket_name: str | None = None

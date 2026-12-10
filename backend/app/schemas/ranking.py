"""Ranking schemas (contract: run_id, service, score, rank)."""

from datetime import datetime

from pydantic import BaseModel, Field, field_validator

from app.domain.constants import RUN_ID_PATTERN


class RankingEntryIn(BaseModel):
    service: str = Field(min_length=1, max_length=64)
    score: float = Field(allow_inf_nan=False, description="Higher score = more likely root cause")


class RankingIngest(BaseModel):
    """Request body of ``POST /incidents/{run_id}/ranking`` (sent by the ML pipeline)."""

    model_name: str = Field(min_length=1, max_length=64, examples=["xgb_ranker"])
    entries: list[RankingEntryIn] = Field(min_length=1, max_length=200)

    @field_validator("entries")
    @classmethod
    def services_must_be_unique(cls, entries: list[RankingEntryIn]) -> list[RankingEntryIn]:
        names = [entry.service for entry in entries]
        if len(names) != len(set(names)):
            raise ValueError("each service may appear only once")
        return entries


class RankingEntryOut(BaseModel):
    rank: int
    service: str
    score: float


class RankingOut(BaseModel):
    run_id: str = Field(pattern=RUN_ID_PATTERN)
    model_name: str
    available_models: list[str]
    generated_at: datetime
    entries: list[RankingEntryOut]

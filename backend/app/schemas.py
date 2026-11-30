from typing import Literal

from pydantic import BaseModel, Field

Verdict = Literal["seguro", "suspeito", "provavel_golpe"]
AnalysisMode = Literal["llm", "heuristic_fallback"]


class HeuristicResult(BaseModel):
    base_score: int = Field(ge=0, le=100)
    suggested_scam_type: str
    extracted_urls: list[str] = Field(default_factory=list)
    extracted_phones: list[str] = Field(default_factory=list)
    red_flags: list[str] = Field(default_factory=list)
    highlighted_phrases: list[str] = Field(default_factory=list)


class AnalyzeJsonRequest(BaseModel):
    text: str = Field(min_length=1, max_length=10000)


class AnalyzeResponse(BaseModel):
    risk_score: int = Field(ge=0, le=100)
    verdict: Verdict
    scam_type: str
    summary: str
    red_flags: list[str] = Field(default_factory=list)
    highlighted_phrases: list[str] = Field(default_factory=list)
    safe_action: str
    extracted_urls: list[str] = Field(default_factory=list)
    extracted_phones: list[str] = Field(default_factory=list)
    analysis_mode: AnalysisMode = "llm"


def score_to_verdict(score: int) -> Verdict:
    if score < 30:
        return "seguro"
    if score < 70:
        return "suspeito"
    return "provavel_golpe"

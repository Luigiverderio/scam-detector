from typing import Literal

from pydantic import BaseModel, Field

Verdict = Literal["seguro", "suspeito", "provavel_golpe"]
AnalysisMode = Literal["llm", "heuristic_fallback"]
Channel = Literal["whatsapp", "sms", "email", "social", "other"]
UrlRiskLevel = Literal["baixo", "medio", "alto"]


class UrlAnalysis(BaseModel):
    url: str
    final_url: str | None = None
    host: str
    uses_https: bool = True
    is_shortener: bool = False
    impersonated_brand: str | None = None
    risk_level: UrlRiskLevel = "baixo"
    flags: list[str] = Field(default_factory=list)


class ManipulationTactic(BaseModel):
    name: str
    description: str


class HeuristicResult(BaseModel):
    base_score: int = Field(ge=0, le=100)
    suggested_scam_type: str
    extracted_urls: list[str] = Field(default_factory=list)
    extracted_phones: list[str] = Field(default_factory=list)
    red_flags: list[str] = Field(default_factory=list)
    highlighted_phrases: list[str] = Field(default_factory=list)
    extracted_values: list[str] = Field(default_factory=list)
    manipulation_tactics: list[ManipulationTactic] = Field(default_factory=list)
    emergency_steps: list[str] = Field(default_factory=list)
    family_alert: str = ""
    wrong_number_scam: bool = False


class AnalyzeJsonRequest(BaseModel):
    text: str = Field(min_length=1, max_length=10000)
    channel: Channel = "whatsapp"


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
    channel: Channel = "whatsapp"
    manipulation_tactics: list[ManipulationTactic] = Field(default_factory=list)
    url_analyses: list[UrlAnalysis] = Field(default_factory=list)
    extracted_values: list[str] = Field(default_factory=list)
    emergency_steps: list[str] = Field(default_factory=list)
    family_alert: str = ""
    llm_fallback_reason: str | None = None


def score_to_verdict(score: int) -> Verdict:
    if score < 30:
        return "seguro"
    if score < 70:
        return "suspeito"
    return "provavel_golpe"

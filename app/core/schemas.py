from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, ConfigDict, Field

CitationStatus = Literal["VERIFIED", "SIMULATED", "UNAVAILABLE"]
AnswerStatus = Literal["GROUNDED", "INSUFFICIENT_EVIDENCE"]
ProviderMode = Literal["extractive", "llm"]
CaseAgentStatus = Literal["SUPPORTED", "CONFLICTING_EVIDENCE", "INSUFFICIENT_EVIDENCE"]
ContradictionSeverity = Literal["LOW", "MEDIUM", "HIGH", "CRITICAL"]


class EvidenceCitation(BaseModel):
    """Structured provenance citation linking a claim or field to an evidence record."""
    source_id: str
    sha256: Optional[str] = None
    field_path: str
    status: CitationStatus
    note: Optional[str] = None


class GroundedClaim(BaseModel):
    """A forensic finding or summary claim paired with explicit grounding status and citations."""
    claim: str
    value: Any = None
    status: CitationStatus
    citations: List[EvidenceCitation] = Field(default_factory=list)


class GroundedAnswer(BaseModel):
    """Strict schema for grounded forensic/legal answers with explicit abstention."""
    status: AnswerStatus
    answer: str
    claims: List[GroundedClaim] = Field(default_factory=list)
    citations: List[EvidenceCitation] = Field(default_factory=list)
    missing_evidence: List[str] = Field(default_factory=list)
    provider_mode: ProviderMode = "extractive"
    retrieval_count: int = 0
    top_score: float = 0.0


class ContradictionItem(BaseModel):
    """Cross-pillar contradiction flagged during case corroboration."""
    model_config = ConfigDict(extra="forbid")

    kind: str
    severity: ContradictionSeverity
    description: str
    source_ids: List[str] = Field(default_factory=list)


class AgentClaim(BaseModel):
    """Strict claim schema for CaseAgent (extra keys forbidden)."""
    model_config = ConfigDict(extra="forbid")

    claim: str
    value: Any = None
    status: CitationStatus
    citations: List[EvidenceCitation] = Field(default_factory=list)


class CaseAgentResult(BaseModel):
    """Strict output schema for the 4-step cross-pillar CaseAgent."""
    model_config = ConfigDict(extra="forbid")

    run_id: str
    case_id: str
    question: str
    status: CaseAgentStatus
    confidence_cap: float = Field(..., ge=0.0, le=1.0)
    planned_tools: List[str] = Field(default_factory=list)
    trace: List[Dict[str, Any]] = Field(default_factory=list)
    claims: List[AgentClaim] = Field(default_factory=list)
    contradictions: List[ContradictionItem] = Field(default_factory=list)
    missing_evidence: List[str] = Field(default_factory=list)
    retries_used: int = Field(default=0, ge=0, le=2)
    created_at: str

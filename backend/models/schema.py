from pydantic import BaseModel,Field
from enum import Enum

class ComponentScores(BaseModel):
    formatting: float = Field(ge=0, le=100)
    keywords: float = Field(ge=0, le=100)
    content: float = Field(ge=0, le=100)
    skill_validation: float = Field(ge=0, le=100)
    ats_compatibility: float = Field(ge=0, le=100)


class JDComparison(BaseModel):
    match_percentage: float = Field(ge=0, le=100)
    semantic_similarity: float = Field(ge=0, le=1)
    matched_keywords: list[str]
    missing_keywords: list[str]
    skills_gap: list[str]


class ValidatedSkill(BaseModel):
    skill: str
    evidence: str

    
class SkillValidationDetails(BaseModel):
    validated : list[ValidatedSkill]  = Field(default_factory=list)
    unvalidated : list[str] = Field(default_factory=list)
    total: int = Field(default=0, ge=0)
    validated_cnt: int = Field(default=0, ge=0)
    validated_pct: float = Field(default=0.0, ge=0, le=100)


class Severity(str, Enum):   # Severity level indicates how serious or important an issue is.
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class IssueDetail(BaseModel):
    issue_title : str
    severity_level : Severity
    ats_impact : str
    explanation : str
    where_it_appears : str
    how_to_fix: str
    action_items :list[str] = Field(default_factory=list)
    example_improvement : str


class IssuesSummary(BaseModel):
       headline: str
       total_issues: int
       by_severity: dict[str, int]

class AnalysisResponse(BaseModel):

    # Overall score
    ats_score: float = Field(ge=0, le=100)

    component_scores: ComponentScores

    # General resume analysis
    issues_summary: IssuesSummary
    detailed_feedback: list[IssueDetail]

    # JD-based analysis (only available when JD is provided)
    jd_comparison: JDComparison | None = None

    # Skill validation
    skill_validation_details: SkillValidationDetails | None = None     # SkillValidationDetails | None  <==>  Optional(SkillValidationDetails)

    # Additional analysis
    suggestions: list[str] = Field(default_factory=list)
    strengths: list[str] = Field(default_factory=list)
    critical_issues: list[str] = Field(default_factory=list)
    skills: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    
    # Human-readable feedback
    interpretation: str = ""
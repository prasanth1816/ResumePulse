from enum import Enum
from pydantic import BaseModel, Field, field_validator, model_validator


class ComponentScores(BaseModel):
    formatting: float = Field(ge=0, le=100)
    keywords: float = Field(ge=0, le=100)
    content: float = Field(ge=0, le=100)
    skill_validation: float = Field(ge=0, le=100)
    ats_compatibility: float = Field(ge=0, le=100)


class JDComparison(BaseModel):
    match_percentage: float = Field(ge=0, le=100)
    semantic_similarity: float = Field(ge=0, le=1)
    matched_keywords: list[str] = Field(default_factory=list)
    missing_keywords: list[str] = Field(default_factory=list)
    skills_gap: list[str] = Field(default_factory=list)


class ValidatedSkill(BaseModel):
    skill: str
    projects: list[str] = Field(default_factory=list)
    evidence: str = ""

    @model_validator(mode='before')
    @classmethod
    def normalize(cls, v):
        if isinstance(v, str):
            return {'skill': v}
        if isinstance(v, dict) and isinstance(v.get('projects'), str):
            v = {**v, 'projects': [v['projects']]}
        return v


class SkillValidationDetails(BaseModel):
    validated: list[ValidatedSkill] = Field(default_factory=list)
    unvalidated: list[str] = Field(default_factory=list)
    total: int = Field(default=0, ge=0)
    validated_count: int = Field(default=0, ge=0)
    validation_pct: float = Field(default=0.0, ge=0, le=100)


class Severity(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


_SEVERITY_MAP = {
    'low': 'low', 'minor': 'low', 'info': 'low', 'informational': 'low',
    'medium': 'medium', 'moderate': 'medium', 'mid': 'medium', 'warning': 'medium',
    'high': 'high', 'major': 'high', 'severe': 'high', 'important': 'high',
    'critical': 'critical', 'blocker': 'critical', 'urgent': 'critical',
}


def _normalize_severity(value):
    if isinstance(value, Severity):
        return value
    if isinstance(value, str):
        return _SEVERITY_MAP.get(value.strip().lower(), 'medium')
    return value


class IssueDetail(BaseModel):
    issue_title: str
    severity_level: Severity
    ats_impact: str
    explanation: str
    where_it_appears: str
    how_to_fix: str
    action_items: list[str] = Field(default_factory=list)
    example_improvement: str

    @field_validator('severity_level', mode='before')
    @classmethod
    def normalize_severity(cls, v):
        return _normalize_severity(v)


class IssuesSummary(BaseModel):
    headline: str = ""
    total_issues: int = 0
    by_severity: dict[str, int] = Field(default_factory=dict)
    items: list[str] = Field(default_factory=list)

    @model_validator(mode='before')
    @classmethod
    def accept_list(cls, v):
        if isinstance(v, list):
            items = [str(x) for x in v]
            return {
                'headline': f'{len(items)} issue(s) found' if items else 'No issues found',
                'total_issues': len(items),
                'by_severity': {},
                'items': items,
            }
        return v

    @field_validator('by_severity', mode='before')
    @classmethod
    def normalize_keys(cls, v):
        if not isinstance(v, dict):
            return v
        out: dict[str, int] = {}
        for key, count in v.items():
            norm = _normalize_severity(str(key))
            norm = norm.value if isinstance(norm, Severity) else str(norm)
            out[norm] = out.get(norm, 0) + int(count)
        return out


class AnalysisResponse(BaseModel):
    ats_score: float = Field(ge=0, le=100)
    component_scores: ComponentScores

    issues_summary: IssuesSummary
    detailed_feedback: list[IssueDetail] = Field(default_factory=list)

    jd_comparison: JDComparison | None = None
    jd_match_analysis: JDComparison | None = None

    skill_validation_details: SkillValidationDetails | None = None

    keyword_match: float = 0.0
    matched_keywords: list[str] = Field(default_factory=list)
    missing_keywords: list[str] = Field(default_factory=list)

    suggestions: list[str] = Field(default_factory=list)
    strengths: list[str] = Field(default_factory=list)
    critical_issues: list[str] = Field(default_factory=list)
    skills: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)

    interpretation: str = ""
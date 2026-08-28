import logging
from logging.handlers import RotatingFileHandler
import sys
import os
from typing import Any, Callable, Dict, Optional, Tuple, TypeVar

LOG_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'logs')
os.makedirs(LOG_DIR, exist_ok=True)

logger = logging.getLogger('ats_resume_scorer')
logger.setLevel(logging.INFO)

# rotate at 5MB, keep last 5 files
file_handler = RotatingFileHandler(
    os.path.join(LOG_DIR, "ats_scorer.log"),
    maxBytes=5 * 1024 * 1024,
    backupCount=5,
    encoding='utf-8',
)
file_handler.setLevel(logging.INFO)
file_handler.setFormatter(logging.Formatter(
    '%(asctime)s - %(levelname)s - %(message)s'
))

console_handler = logging.StreamHandler(sys.stdout)
console_handler.setLevel(logging.WARNING)
console_handler.setFormatter(logging.Formatter('%(levelname)s: %(message)s'))

if not logger.handlers:
    logger.addHandler(file_handler)
    logger.addHandler(console_handler)


class ATSBaseError(Exception):
    """Base class for ATS errors."""
    def __init__(self, message: str, user_message: Optional[str] = None, **kwargs):
        super().__init__(message)
        self.message = message
        self.user_message = user_message or 'An error occurred. Please try again.'
        self.context: Dict[str, Any] = kwargs  # keep extra info instead of dropping it


class FileUploadError(ATSBaseError):
    pass


class FileParsingError(ATSBaseError):
    pass

class FileValidationError(ATSBaseError):
    pass

class TextExtractionError(ATSBaseError):
    pass


def log_error(error: Exception, context: Optional[str] = None, **kwargs) -> None:
    """Log an error with its traceback."""
    extra_info = f" | extra={kwargs}" if kwargs else ""
    logger.error(f"Error in {context or 'unknown'}: {error}{extra_info}", exc_info=error)


def log_warning(message: str, context: Optional[str] = None, **kwargs) -> None:
    extra_info = f" | extra={kwargs}" if kwargs else ""
    logger.warning(f"{context}: {message}{extra_info}" if context else f"{message}{extra_info}")


def log_info(message: str, context: Optional[str] = None, **kwargs) -> None:
    extra_info = f" | extra={kwargs}" if kwargs else ""
    logger.info(f"{context}: {message}{extra_info}" if context else f"{message}{extra_info}")


T = TypeVar('T')


def with_fallback(
    primary_func: Callable[..., T],
    fallback_func: Callable[..., T],
    *args,
    log_fallback: bool = True,
    **kwargs
) -> Tuple[T, bool]:
    """Try primary_func, fall back to fallback_func if it fails. Returns (result, used_fallback)."""
    kwargs.pop('error_category', None)  # some old callers still pass this
    try:
        return primary_func(*args, **kwargs), False
    except Exception as primary_error:
        if log_fallback:
            log_warning(f"Primary method failed, trying fallback: {primary_error}", context="with_fallback")
        try:
            return fallback_func(*args, **kwargs), True
        except Exception as fallback_error:
            log_error(fallback_error, context="fallback")
            raise


def get_default_grammar_results() -> Dict:
    return {
        'total_errors':          0,
        'critical_errors':       [],
        'moderate_errors':       [],
        'minor_errors':          [],
        'grammar_score':         100,
        'penalty_applied':       0,
        'error_free_percentage': 100,
        '_component_status':     'unavailable',
        '_note':                 'Grammar checking unavailable.',
    }


def get_default_location_results() -> Dict:
    return {
        'location_found':     False,
        'detected_locations': [],
        'privacy_risk':       'unknown',
        'recommendations':    ['Location detection unavailable.'],
        'penalty_applied':    0,
        '_component_status':  'unavailable',
        '_note':              'Location detection unavailable.',
    }


def get_default_skill_validation_results() -> Dict:
    # keys match schema.SkillValidationDetails, safe to unpack straight into it
    return {
        'validated':          [],
        'unvalidated':        [],
        'total':               0,
        'validated_cnt':       0,
        'validated_pct':       0.0,
        '_component_status':  'unavailable',
        '_note':               'Skill validation unavailable.',
    }


def get_default_jd_comparison_results() -> Dict:
    # keys match schema.JDComparison
    return {
        'semantic_similarity': 0.0,
        'matched_keywords':    [],
        'missing_keywords':    [],
        'skills_gap':          [],
        'match_percentage':    0.0,
        '_component_status':   'unavailable',
        '_note':               'JD comparison unavailable.',
    }
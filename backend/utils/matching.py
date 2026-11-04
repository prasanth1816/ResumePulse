import re
from typing import Dict, List

from rapidfuzz import fuzz, process

SKILL_ALIASES: Dict[str, str] = {
    'reactjs':       'react',
    'react.js':      'react',
    'react js':      'react',
    'angularjs':     'angular',
    'vuejs':         'vue',
    'vue.js':        'vue',
    'vue js':        'vue',
    'nextjs':        'next.js',
    'next js':       'next.js',
    'nodejs':        'node.js',
    'node js':       'node.js',
    'node':          'node.js',
    'expressjs':     'express',
    'express.js':    'express',
    'springboot':    'spring boot',
    'golang':        'go',
    'ml':            'machine learning',
    'ai':            'artificial intelligence',
    'nlp':           'natural language processing',
    'cv':            'computer vision',   # NOTE: on a resume "CV" often means curriculum vitae
    'k8s':           'kubernetes',
    'sklearn':       'scikit-learn',
    'scikit learn':  'scikit-learn',
    'postgres':      'postgresql',
    'dotnet':        '.net',
    'tailwindcss':   'tailwind',
    'amazon web services': 'aws',
    'google cloud':  'gcp',
    'google cloud platform': 'gcp',
    'pyspark':       'spark',
    'huggingface':   'hugging face',
    'js':            'javascript',
    'ts':            'typescript',
    'mongo':         'mongodb',
    'tf':            'tensorflow',
    'html5':         'html',
    'css3':          'css',
    'c plus plus':   'c++',
    'restful api':   'rest api',
    'restful apis':  'rest api',
    'rest apis':     'rest api',
}

# Strings shorter than this must match exactly (no fuzzy), because short
# names differ by one letter all the time (e.g. "rust" vs "trust").
MIN_FUZZY_LEN = 6


def normalize_skill(skill: str) -> str:
    if not isinstance(skill, str):
        return ''
    cleaned = re.sub(r'\s+', ' ', skill.strip().lower())
    # strip bullets / trailing punctuation, but keep leading '.' (".net")
    cleaned = cleaned.lstrip('•*-– ').rstrip('.,;: ')
    if cleaned in SKILL_ALIASES:
        return SKILL_ALIASES[cleaned]
    # treat hyphens as spaces: "machine-learning" == "machine learning"
    cleaned = cleaned.replace('-', ' ')
    return SKILL_ALIASES.get(cleaned, cleaned)


def _numbers_compatible(a: str, b: str) -> bool:
    """'python 2' vs 'python 3' must not match; 'python 3' vs 'python' may."""
    nums_a = re.findall(r'\d+', a)
    nums_b = re.findall(r'\d+', b)
    if nums_a and nums_b:
        return nums_a == nums_b
    return True


def fuzzy_match_keywords(
    resume_keywords: List[str],
    jd_keywords: List[str],
    threshold: int = 80,
) -> Dict[str, List[str]]:
    resume_normalized: Dict[str, str] = {}
    for kw in resume_keywords or []:
        canon = normalize_skill(kw)
        if canon:
            resume_normalized.setdefault(canon, kw)      # first one wins

    jd_normalized: Dict[str, str] = {}
    for kw in jd_keywords or []:
        canon = normalize_skill(kw)
        if canon:
            jd_normalized.setdefault(canon, kw)          # also de-duplicates "React" / "ReactJS"

    # Spaces removed, so "tensor flow" == "tensorflow"
    resume_squashed = {c.replace(' ', '') for c in resume_normalized}

    matched_jd_originals = []
    missing_jd_originals = []

    for jd_canon, jd_original in jd_normalized.items():
        # 1. Exact canonical match
        if jd_canon in resume_normalized or jd_canon.replace(' ', '') in resume_squashed:
            matched_jd_originals.append(jd_original)
            continue

        # 2. Fuzzy match, only for reasonably long strings with compatible version numbers
        matched = False
        if len(jd_canon) >= MIN_FUZZY_LEN:
            candidates = [
                rc for rc in resume_normalized
                if len(rc) >= MIN_FUZZY_LEN and _numbers_compatible(jd_canon, rc)
            ]
            if candidates:
                best = process.extractOne(
                    jd_canon,
                    candidates,
                    scorer=fuzz.token_sort_ratio,
                    score_cutoff=threshold,
                )
                matched = best is not None

        if matched:
            matched_jd_originals.append(jd_original)
        else:
            missing_jd_originals.append(jd_original)

    return {
        'matched': sorted(matched_jd_originals, key=str.lower),
        'missing': sorted(missing_jd_originals, key=str.lower),
    }
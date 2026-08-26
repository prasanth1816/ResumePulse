"""
ResumePulse -  ###  ..........Scoring Business Logic Configuration............# 

Seperated From config.py on purpose ...in future if we need to change our logic then we can  tune to change scoring behavior, without
touching app wiring at all. 
"""
# ------------------------------------------------------------------------------------------ #

# <------------  Score component weights (must sum to 100) ----------------->

SCORE_WEIGHTS = {
    "formatting": 20,
    "keywords": 25,
    "content": 25,
    "skill_validation": 15,
    "ats_compatibility": 15,
}

# ---------------------------------------------------------------------------------------------#

# Sub-component weights (each dict sums to 100 WITHIN its own component)


# For Formatting --- >

FORMATTING_SUBWEIGHTS = {
    "section_order_logical": 20,
    "standard_section_headers": 20,
    "consistent_date_formatting": 15,
    "bullet_point_structure": 20,
    "whitespace_length_balance": 15,
    "font_consistency": 10,
}


# For Keywords----->

KEYWORDS_SUBWEIGHTS = {
    "exact_match": 40,
    "synonym_related_match": 25,
    "keyword_placement": 15,
    "missing_critical_keywords_penalty": 20,
}


# For Content----->

CONTENT_SUBWEIGHTS = {
    "quantified_achievements": 35,
    "action_verb_usage": 20,
    "result_oriented_phrasing": 20,
    "grammar_clarity": 15,
    "relevance_to_role": 10,
}

# For Skills ------>

SKILL_VALIDATION_SUBWEIGHTS = {
    "skill_evidence_in_experience": 45,
    "skill_recency": 20,
    "certification_backing": 15,
    "no_skill_overclaim": 20,
}

# For Machine Screening 

ATS_COMPATIBILITY_SUBWEIGHTS = {
    "no_tables_columns_text_boxes": 30,
    "no_images_icons_graphics": 20,
    "file_format_compatibility": 20,
    "contact_info_in_body": 15,
    "standard_fonts": 15,
}


# raw keyword/lexical overlap vs. embedding-based semantic similarity   (used only when a JD is supplied)

JD_KEYWORD_WEIGHT = 0.6
JD_SEMANTIC_WEIGHT = 0.4

# catch a weight edit that breaks totals at importing time 

def _validate_weights() -> None:
    if sum(SCORE_WEIGHTS.values()) != 100:                  # score_wts.....sum <=100 ??
        raise ValueError("SCORE_WEIGHTS must sum to 100")

    for name, subweights in [
        ("FORMATTING_SUBWEIGHTS", FORMATTING_SUBWEIGHTS),
        ("KEYWORDS_SUBWEIGHTS", KEYWORDS_SUBWEIGHTS),
        ("CONTENT_SUBWEIGHTS", CONTENT_SUBWEIGHTS),
        ("SKILL_VALIDATION_SUBWEIGHTS", SKILL_VALIDATION_SUBWEIGHTS),
        ("ATS_COMPATIBILITY_SUBWEIGHTS", ATS_COMPATIBILITY_SUBWEIGHTS),
    ]:
        if sum(subweights.values()) != 100:                # for each cat -> sub_wt.......sum <=100 ??
            raise ValueError(f"{name} must sum to 100")

    if abs(JD_KEYWORD_WEIGHT + JD_SEMANTIC_WEIGHT - 1.0) >= 1e-9:      # JD_K + JD_S 
        raise ValueError(
            "JD_KEYWORD_WEIGHT + JD_SEMANTIC_WEIGHT must sum to 1.0"
        )

_validate_weights()  # Function Call (Check)
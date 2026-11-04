import logging

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import Response

from backend.api.auth import get_current_user
from backend.models.schema import (
    AnalysisResponse,
    ComponentScores,
    JDComparison,
    SkillValidationDetails,
)

logger = logging.getLogger('ResumePulse')

router = APIRouter(prefix='/api/v1', tags=['Analysis'])


@router.post('/analyze-resume', response_model=AnalysisResponse)
async def analyze_resume(
    request: Request,
    resume: UploadFile = File(..., description='Resume file — PDF or DOCX, max 5 MB'),
    job_description: str = Form('', description='Job description text (optional)'),
    user_id: str = Depends(get_current_user),
):
    nlp      = request.app.state.nlp
    embedder = request.app.state.embedder

    filename = resume.filename or 'resume'

    # 1. Read and parse the file
    try:
        file_bytes = await resume.read()

        from backend.services.resume_parser import parse_resume

        resume_text, _metadata = parse_resume(file_bytes, filename)
        logger.info(f"Parsed '{filename}': {len(resume_text)} chars extracted")

    except Exception as exc:
        logger.error(f'File parsing failed: {exc}')
        raise HTTPException(
            status_code=422,
            detail=f'Could not read or parse the resume: {exc}',
        )

    # 2. Full analysis pipeline
    try:
        from backend.services.resume_analyzer import analyze_full_resume

        result = analyze_full_resume(
            resume_text=resume_text,
            nlp=nlp,
            embedder=embedder,
            job_description=job_description,
        )
    except Exception as exc:
        logger.error(f'Full analysis pipeline failed: {exc}')
        raise HTTPException(status_code=500, detail=f'Analysis pipeline failed: {exc}')

    # 3. Build the response
    try:
        jd_raw = result.get('jd_comparison')
        jd_comparison_result = None
        if jd_raw:
            jd_comparison_result = JDComparison(
                match_percentage=round(float(jd_raw.get('match_percentage', 0.0)), 1),
                semantic_similarity=round(float(jd_raw.get('semantic_similarity', 0.0)), 3),
                matched_keywords=jd_raw.get('matched_keywords', [])[:20],
                missing_keywords=jd_raw.get('missing_keywords', [])[:15],
                skills_gap=jd_raw.get('skills_gap', [])[:10],
            )

        svd_raw = result.get('skill_validation_details') or {}
        skill_val_details = SkillValidationDetails(
            validated=svd_raw.get('validated', []),
            unvalidated=svd_raw.get('unvalidated', []),
            total=svd_raw.get('total', 0),
            validated_count=svd_raw.get('validated_count', 0),
            validation_pct=svd_raw.get('validation_pct', 0.0),
        )

        # issues_summary may arrive as a list of titles; convert it to a dict
        feedback   = result.get('detailed_feedback', [])
        issues_raw = result['issues_summary']

        if isinstance(issues_raw, list):
            counts: dict[str, int] = {}
            for item in feedback:
                sev = item.get('severity_level') if isinstance(item, dict) else getattr(item, 'severity_level', None)
                sev = getattr(sev, 'value', sev)
                key = str(sev).strip().lower() if sev else 'medium'
                counts[key] = counts.get(key, 0) + 1

            issues_raw = {
                'headline': f'{len(issues_raw)} issue(s) found' if issues_raw else 'No issues found',
                'total_issues': len(issues_raw),
                'by_severity': counts,
                'items': [str(x) for x in issues_raw],
            }

        response = AnalysisResponse(
            ats_score=result['ats_score'],
            component_scores=ComponentScores(**result['component_scores']),
            issues_summary=issues_raw,
            detailed_feedback=feedback,
            jd_comparison=jd_comparison_result,
            jd_match_analysis=jd_comparison_result,
            skill_validation_details=skill_val_details,
            keyword_match=jd_comparison_result.match_percentage if jd_comparison_result else 0.0,
            matched_keywords=result.get('matched_keywords', []),
            missing_keywords=result.get('missing_keywords', []),
            skills=list(result.get('skills', []))[:20],
            suggestions=result.get('suggestions', []),
            strengths=result.get('strengths', []),
            critical_issues=result.get('critical_issues', []),
            interpretation=result.get('interpretation', ''),
        )
    except Exception as exc:
        logger.error(f'Building response failed: {exc}')
        raise HTTPException(status_code=500, detail=f'Could not build the response: {exc}')

    # 4. Save to history (non-blocking)
    try:
        from backend.database.supabase_db import save_analysis
        await save_analysis(user_id, filename, result)
    except Exception as exc:
        logger.warning(f'History save failed (non-blocking): {exc}')

    return response


@router.get('/health')
async def health_check(request: Request):
    """Health check — confirms models are loaded and the API is ready."""
    return {
        'status':          'healthy',
        'nlp_loaded':      request.app.state.nlp is not None,
        'embedder_loaded': request.app.state.embedder is not None,
    }


@router.get('/history')
async def get_history(user_id: str = Depends(get_current_user)):
    """Return the signed-in user's past analyses (identity comes from the JWT)."""
    from backend.database.supabase_db import get_user_history
    try:
        return await get_user_history(user_id)
    except Exception as exc:
        logger.error(f'History fetch failed: {exc}')
        raise HTTPException(status_code=500, detail=f'Could not load history: {exc}')


@router.delete('/history/{analysis_id}')
async def delete_history_entry(
    analysis_id: str,
    user_id: str = Depends(get_current_user),
):
    """Delete one analysis from the signed-in user's history."""
    from backend.database.supabase_db import delete_analysis
    try:
        success = await delete_analysis(analysis_id, user_id)
        if not success:
            raise HTTPException(status_code=404, detail='Analysis not found or not owned by this user.')
        return {'status': 'deleted', 'id': analysis_id}
    except HTTPException:
        raise
    except Exception as exc:
        logger.error(f'History delete failed: {exc}')
        raise HTTPException(status_code=500, detail=f'Could not delete: {exc}')


@router.post('/generate-pdf')
async def generate_pdf(
    data: AnalysisResponse,
    user_id: str = Depends(get_current_user),
):
    from backend.services.report_generator import generate_html_reports
    from backend.services.pdf_export import generate_combined_pdf

    try:
        html_docs = generate_html_reports(data.model_dump())
        pdf_bytes = generate_combined_pdf(html_docs)

        return Response(
            content=pdf_bytes,
            media_type='application/pdf',
            headers={'Content-Disposition': 'attachment; filename=ats_report.pdf'},
        )
    except Exception as e:
        logger.error(f'Failed to generate PDF: {e}')
        raise HTTPException(status_code=500, detail=f'Failed to generate PDF: {e}')


@router.get('/history/{analysis_id}/pdf')
async def generate_history_pdf(
    analysis_id: str,
    user_id: str = Depends(get_current_user),
):
    from backend.database.supabase_db import get_user_history
    from backend.services.report_generator import generate_html_reports
    from backend.services.pdf_export import generate_combined_pdf

    history = await get_user_history(user_id)
    analysis_data = next(
        (item['analysis_result'] for item in history if item['id'] == analysis_id),
        None,
    )

    if not analysis_data:
        raise HTTPException(status_code=404, detail='Analysis not found')

    try:
        html_docs = generate_html_reports(analysis_data)
        pdf_bytes = generate_combined_pdf(html_docs)

        return Response(
            content=pdf_bytes,
            media_type='application/pdf',
            headers={'Content-Disposition': f'attachment; filename=ats_report_{analysis_id}.pdf'},
        )
    except Exception as e:
        logger.error(f'Failed to generate PDF for history: {e}')
        raise HTTPException(status_code=500, detail=f'Failed to generate PDF: {e}')
from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import Depends

from app.database import get_session
from app.models import Problem
from app.templates_config import templates

router = APIRouter(tags=["views"])

@router.get("/", response_class=HTMLResponse)
async def home(request: Request, session: AsyncSession = Depends(get_session)):
    """Home: list available problems."""
    result = await session.execute(select(Problem).order_by(Problem.id))
    problems = result.scalars().all()
    return templates.TemplateResponse(
        request=request,
        name="home.html",
        context={"problems": problems},
    )

from fastapi import HTTPException

from app.problems import load_example

@router.get("/problems/{problem_id}", response_class=HTMLResponse)
async def problem_detail(
    problem_id: str,
    request: Request,
    session: AsyncSession = Depends(get_session),
):
    """Show a problem's statement and its public example (test case 1)."""
    problem = await session.get(Problem, problem_id)
    if problem is None:
        raise HTTPException(status_code=404, detail="Problem not found")

    example = load_example(problem_id)
    return templates.TemplateResponse(
        request=request,
        name="problem.html",
        context={"request": request, "problem": problem, "example": example},
    )

from fastapi import Form
from fastapi.responses import RedirectResponse
from sqlalchemy import select

from app.services import ProblemNotFound, create_submission

@router.get("/submit", response_class=HTMLResponse)
async def submit_form(
    request: Request,
    problem: str | None = None,
    session: AsyncSession = Depends(get_session),
):
    """Show the submit form, optionally pre-selecting a problem from the URL."""
    result = await session.execute(select(Problem).order_by(Problem.id))
    problems = result.scalars().all()
    return templates.TemplateResponse(
        request=request,
        name="submit.html",
        context={"request": request, "problems": problems, "selected": problem},
    )

@router.post("/submit")
async def submit_post(
    request: Request,
    problem_id: str = Form(...),
    language: str = Form(...),
    source_code: str = Form(...),
    session: AsyncSession = Depends(get_session),
):
    """Handle the submit form, then redirect to the submission detail."""
    try:
        submission = await create_submission(
            session, problem_id, language, source_code
        )
    except ProblemNotFound:
        raise HTTPException(status_code=404, detail="Problem not found")

    return RedirectResponse(url=f"/submissions/{submission.id}", status_code=303)

from app.models import Submission

@router.get("/submissions", response_class=HTMLResponse)
async def submissions_list(
    request: Request,
    session: AsyncSession = Depends(get_session),
):
    """List all submissions, newest first."""
    result = await session.execute(
        select(Submission).order_by(Submission.created_at.desc()).limit(100)
    )
    submissions = result.scalars().all()
    return templates.TemplateResponse(
        request=request,
        name="submissions.html",
        context={"request": request, "submissions": submissions},
    )

@router.get("/submissions/{submission_id}", response_class=HTMLResponse)
async def submission_detail(
    submission_id: str,
    request: Request,
    session: AsyncSession = Depends(get_session),
):
    """Show one submission's full detail, including the submitted code."""
    submission = await session.get(Submission, submission_id)
    if submission is None:
        raise HTTPException(status_code=404, detail="Submission not found")
    return templates.TemplateResponse(
        request=request,
        name="submission.html",
        context={"request": request, "submission": submission},
    )

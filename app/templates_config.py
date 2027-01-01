from pathlib import Path

from fastapi.templating import Jinja2Templates

from app.enums import StatusEnum, VerdictEnum

TEMPLATES_DIR = Path(__file__).resolve().parent / "templates"

templates = Jinja2Templates(directory=str(TEMPLATES_DIR))

def status_color(status: str, verdict: str | None = None) -> str:
    """Return the Tailwind text-color class for a submission's state."""
    if status == StatusEnum.ERROR:
        return "text-sys"
    if status in (StatusEnum.QUEUED, StatusEnum.JUDGING):
        return "text-neutral"
    if verdict == VerdictEnum.AC:
        return "text-ok"
    return "text-fail" 

# Make the helper available inside all templates.
templates.env.globals["status_color"] = status_color

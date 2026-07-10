from functools import lru_cache
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape

TEMPLATES_DIR = Path(__file__).resolve().parent.parent / "templates"


@lru_cache(maxsize=1)
def _get_jinja_env() -> Environment:
    return Environment(
        loader=FileSystemLoader(str(TEMPLATES_DIR)),
        autoescape=select_autoescape(["html", "xml"]),
    )

def _resolve_template_name(template_name: str) -> str:
    if template_name.startswith("emails/"):
        return template_name if template_name.endswith(".html") else f"{template_name}.html"
    return f"emails/{template_name}.html"

def render_email_template(template_name: str, context: dict) -> str:
    return _get_jinja_env().get_template(_resolve_template_name(template_name)).render(**context)

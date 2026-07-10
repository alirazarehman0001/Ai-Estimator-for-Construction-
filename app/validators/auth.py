from app.exceptions import APIException

def normalize_email(email: str) -> str:
    return email.strip().lower()

def default_name_from_email(email: str) -> str:
    return email.split("@")[0].strip()[:50]


def email_already_exists() -> APIException:
    return APIException(
        status_code=409,
        error_code="EMAIL_ALREADY_EXISTS",
        message="An account with this email already exists.",
    )
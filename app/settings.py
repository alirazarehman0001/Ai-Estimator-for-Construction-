import logging.config
from typing import Any

from pydantic import computed_field
from pydantic_settings import BaseSettings, SettingsConfigDict
from dotenv import load_dotenv
load_dotenv()


class Settings(BaseSettings):
    API_V1_STR: str = "/api/v1"
    SECRET_KEY: str = ""
    DB_USERNAME: str = ""
    DB_HOST: str = ""
    DB_PORT: str = ""
    DB_PASSWORD: str = ""
    DB_NAME: str = ""

    PRODUCT_NAME: str ="AI EMTIMATOR"
    PRODUCT_DESCRIPTION: str = "AI Estimator for Construction"
    COMPANY_NAME: str ="AI EMTIMATOR"
    PRODUCT_VERSION: str ="0.1.0"

    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 1

    BACKEND_CORS_ORIGINS: str = "*"

    @computed_field
    @property
    def SQLALCHEMY_DATABASE_URI(self) -> str:
        return (
            f"postgresql://{self.DB_USERNAME}:{self.DB_PASSWORD}"
            f"@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}"
        )
    
    SQL_ECHO: bool = False

    LOGGING: dict[str, Any] = {
        "version": 1,
        "disable_existing_loggers": False,
        "formatters": {
            "default": {"format": "%(asctime)s  %(name)s  %(levelname)s  %(message)s"}
        },
        "handlers": {
            "console": {
                "class": "logging.StreamHandler",
                "formatter": "default",
            }
        },
        "loggers": {
            "": {
                "handlers": ["console"],
                "level": "INFO",
            }
        },
    }

    OTP_EXPIRE_MINUTES: int = 10
    OTP_LENGTH: int = 6

    SMTP_HOST: str = "localhost"
    SMTP_PORT: int = 1025
    SMTP_USER: str = ""
    SMTP_PASSWORD: str = ""
    SMTP_FROM_EMAIL: str = "noreply@learnerscruise.com"
    SMTP_FROM_NAME: str = "LearnersCruise"
    SMTP_VALIDATE_CERTS: bool = True
    FRONTEND_URL: str = "http://localhost:5173"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    @property
    def CORS_ALLOW_ORIGINS(self):
        return self.BACKEND_CORS_ORIGINS.split(",")


settings = Settings()

logging.config.dictConfig(settings.LOGGING)
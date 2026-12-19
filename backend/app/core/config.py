from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT_DIR = Path(__file__).resolve().parent.parent.parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ROOT_DIR / ".env", extra="ignore")

    APP_NAME: str = "ShuttleSlot"
    APP_ENV: str = "development"
    SECRET_KEY: str = "shuttleslot-dev-secret-key-2026-db-lab"
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRE_HOURS: int = 12

    DB_DRIVER: str = "ODBC Driver 18 for SQL Server"
    DB_SERVER: str = r".\SQLEXPRESS"
    DB_NAME: str = "ShuttleSlotDB"
    DB_TRUSTED_CONNECTION: bool = True
    DB_TRUST_SERVER_CERTIFICATE: bool = True
    DB_USER: str = ""
    DB_PASSWORD: str = ""

    def odbc_connection_string(self) -> str:
        parts = [
            f"DRIVER={{{self.DB_DRIVER}}}",
            f"SERVER={self.DB_SERVER}",
            f"DATABASE={self.DB_NAME}",
        ]
        if self.DB_TRUSTED_CONNECTION:
            parts.append("Trusted_Connection=yes")
        else:
            parts.append(f"UID={self.DB_USER}")
            parts.append(f"PWD={self.DB_PASSWORD}")
        if self.DB_TRUST_SERVER_CERTIFICATE:
            parts.append("TrustServerCertificate=yes")
        return ";".join(parts) + ";"


settings = Settings()

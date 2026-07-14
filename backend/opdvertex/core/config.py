from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+psycopg://opdvertex:opdvertex@localhost:5432/opdvertex"
    cors_origins: str = "http://localhost:5173"
    # NOT ".local" - pydantic's EmailStr (email-validator) rejects .local as
    # an IANA special-use reserved TLD, which would make this seeded account
    # unable to log in through the API's own validation.
    bootstrap_admin_email: str = "admin@opdvertex.com"
    bootstrap_admin_password: str | None = None
    # Demo doctor/patient accounts (KAN-24) - unlike the admin bootstrap
    # above, these are optional: unset in an environment, seeding is
    # silently skipped rather than raising, since these are a local/dev
    # convenience, not a requirement for the system to be usable.
    seed_doctor_email: str = "doctor@opdvertex.com"
    seed_doctor_password: str | None = None
    seed_patient_email: str = "patient@opdvertex.com"
    seed_patient_password: str | None = None
    cookie_secure: bool = False
    mongo_url: str = "mongodb://localhost:27017"
    mongo_db_name: str = "opdvertex"
    transcription_service_url: str = "http://transcription:8000"
    summarization_service_url: str = "http://summarization:8000"
    email_smtp_host: str = "mailpit"
    email_smtp_port: int = 1025
    # Plain str, not EmailStr - this is just an SMTP header value, and ".com"
    # (not ".local") avoids the reserved-TLD validation trap documented above.
    email_from_address: str = "noreply@opdvertex.com"

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


settings = Settings()

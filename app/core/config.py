from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    PROJECT_NAME: str = "RFID Safety Dashboard"
    DATABASE_URL: str

    SECRET_KEY: str
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    
    ALERT_ESCALATION_MINUTES: int = 5

    class Config:
        env_file = ".env"


settings = Settings()
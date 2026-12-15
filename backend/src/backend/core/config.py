from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        frozen=True,
    )

    SECRET_KEY: SecretStr
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    DB_HOST: str = "localhost"
    DB_PORT: int = 3306
    DB_USER: str
    DB_PASSWORD: SecretStr
    DB_NAME: str
    DB_MIN_POOL_SIZE: int = 1
    DB_MAX_POOL_SIZE: int = 10
    FRONTEND_ORIGIN: str = "http://localhost:3000"

    @property
    def aiomysql_pool_kwargs(self) -> dict:
        return {
            "host": self.DB_HOST,
            "port": self.DB_PORT,
            "user": self.DB_USER,
            "password": self.DB_PASSWORD,
            "db": self.DB_NAME,
            "minsize": self.DB_MIN_POOL_SIZE,
            "maxsize": self.DB_MAX_POOL_SIZE,
            "charset": "utf8mb4",
            "cursorclass": None,
            "autocommit": False,
        }


settings = Settings()  # pyright: ignore[reportCallIssue]

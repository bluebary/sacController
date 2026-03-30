from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    app_name: str = "SAC"
    debug: bool = False

    database_url: str = "postgresql+asyncpg://sac:sac_dev_password@localhost:5432/sac"

    redis_url: str = "redis://localhost:6379/0"

    guacd_host: str = "localhost"
    guacd_port: int = 4822

    session_idle_timeout: int = 900

    jwt_private_key: str = ""
    encryption_key: str = ""

    smtp_host: str = "localhost"
    smtp_port: int = 1025
    smtp_username: str = ""
    smtp_password: str = ""
    smtp_from: str = "sac@localhost"
    smtp_tls: bool = False

    cors_origins: list[str] = ["http://localhost:3000", "http://localhost:5173"]

    recording_storage_path: str = "/var/sac/recordings"
    sftp_max_file_size: int = 104857600  # 100MB

    vault_master_key: str = ""

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


settings = Settings()

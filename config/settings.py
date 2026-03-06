import os
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field

class Settings(BaseSettings):
    ENVIRONMENT: str = Field(default="development", description="Environment app berjalan")
    LOG_LEVEL: str = Field(default="INFO", description="Level logging sistem")

    # MT5
    MT5_LOGIN: int = Field(..., description="Nomor akun login MetaTrader 5")
    MT5_PASSWORD: str = Field(..., description="Password akun MetaTrader 5")
    MT5_SERVER: str = Field(..., description="Nama server broker")
    MT5_PATH: str = Field(..., description="Path absolut ke file terminal64.exe")

    # MEGA LLM API
    MEGA_API_KEY: str = Field(..., description="API Key utama untuk Mega LLM")
    MEGA_API_BASE: str = Field(default="https://ai.megallm.io/v1", description="Base URL API Mega LLM")
    MEGA_MODEL: str = Field(default="deepseek-ai/deepseek-v3.1", description="Model Mega LLM yang digunakan")

    # DATABASE
    DATABASE_URL: str = Field(..., description="Koneksi URL ke database PostgreSQL")
    REDIS_URL: str = Field(..., description="Koneksi URL ke Redis")

    # TRADING RISK
    TARGET_SYMBOL: str = Field(default="XAUUSD", description="Symbol utama yang ditradingkan")
    MAX_RISK_PER_TRADE_PERCENT: float = Field(default=1.0, description="Maksimal resiko per trade")
    ATR_SL_MULTIPLIER: float = Field(default=1.5, description="Pengali ATR Stop Loss")
    ATR_TP_MULTIPLIER: float = Field(default=3.0, description="Pengali ATR Take Profit")

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )

settings = Settings()
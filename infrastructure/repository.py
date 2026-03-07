# File: infrastructure/repository.py
from sqlalchemy.ext.asyncio import AsyncSession
from infrastructure.models import TradeLog
from infrastructure.database import AsyncSessionLocal
from loguru import logger

class LogRepository:
    async def save_log(self, log_data: dict):
        """Menyimpan rekam jejak keputusan ke PostgreSQL secara asinkron."""
        async with AsyncSessionLocal() as session:
            try:
                new_log = TradeLog(**log_data)
                session.add(new_log)
                await session.commit()
                logger.debug("💾 Rekam jejak berhasil disimpan ke Database.")
            except Exception as e:
                await session.rollback()
                logger.error(f"❌ Gagal menyimpan log ke PostgreSQL: {e}")

# Singleton instance
log_repository = LogRepository()
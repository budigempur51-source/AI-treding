# File: init_db.py
import asyncio
from loguru import logger
from infrastructure.database import engine, Base
# Wajib import models agar SQLAlchemy mengenali tabel yang mau dibuat
from infrastructure.models import TradeLog 

async def init_models():
    logger.info("Membangun skema tabel di PostgreSQL...")
    async with engine.begin() as conn:
        # Hati-hati: drop_all akan menghapus data lama jika ada. 
        # Untuk tahap development awal ini aman.
        # await conn.run_sync(Base.metadata.drop_all) 
        
        await conn.run_sync(Base.metadata.create_all)
    logger.info("✅ Tabel berhasil dibuat/diverifikasi di Database!")
    await engine.dispose()

if __name__ == "__main__":
    asyncio.run(init_models())
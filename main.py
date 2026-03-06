from fastapi import FastAPI
from contextlib import asynccontextmanager
from loguru import logger
import uvicorn

# Import modul yang sudah kita buat sebelumnya
from config.settings import settings
from infrastructure.cache import check_redis_connection, redis_client
from infrastructure.database import engine

# ==========================================
# ⚙️ LIFESPAN MANAGER (STARTUP & SHUTDOWN)
# ==========================================
@asynccontextmanager
async def lifespan(app: FastAPI):
    # --- PROSES STARTUP ---
    logger.info("🚀 Memulai AI Swing Trading Bot (XAUUSD Focus)...")
    
    # 1. Cek Koneksi Redis Cache
    redis_ok = await check_redis_connection()
    if not redis_ok:
        logger.warning("⚠️ Peringatan: Redis tidak terhubung. (Abaikan jika belum setup Docker)")

    # 2. Cek Koneksi PostgreSQL Database
    try:
        async with engine.begin() as conn:
            logger.info("✅ Berhasil terhubung ke PostgreSQL Database")
    except Exception as e:
        logger.error(f"❌ Gagal terhubung ke PostgreSQL. (Abaikan jika belum setup Docker). Error: {e}")

    # 3. Validasi Parameter Trading Utama
    logger.info(f"🎯 Target Symbol: {settings.TARGET_SYMBOL}")
    logger.info(f"🛡️ Max Risk per Trade: {settings.MAX_RISK_PER_TRADE_PERCENT}% dari Balance")
    
    # Menyerahkan kontrol ke aplikasi utama
    yield 
    
    # --- PROSES SHUTDOWN ---
    logger.info("🛑 Menerima sinyal berhenti. Mematikan AI Swing Trading Bot...")
    # Tutup koneksi agar tidak ada memory leak
    await redis_client.aclose()
    await engine.dispose()
    logger.info("✅ Semua koneksi infrastruktur ditutup dengan aman. Goodbye!")

# ==========================================
# 🌐 INISIALISASI FASTAPI
# ==========================================
app = FastAPI(
    title="AI Swing Bot XAUUSD API",
    description="Core Engine API untuk Trading Bot Berbasis AI tingkat Enterprise",
    version="1.0.0",
    lifespan=lifespan
)

# Endpoint dasar untuk mengecek status server (Health Check)
@app.get("/", tags=["System"])
async def root():
    return {
        "status": "online",
        "bot_name": "AI Swing Trading Bot",
        "symbol": settings.TARGET_SYMBOL,
        "environment": settings.ENVIRONMENT
    }

# ==========================================
# 🚀 ENTRY POINT
# ==========================================
if __name__ == "__main__":
    # Menjalankan server web Uvicorn secara programatis
    logger.info("Memulai server Uvicorn...")
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
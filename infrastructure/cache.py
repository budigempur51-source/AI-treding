import redis.asyncio as redis
from config.settings import settings
from loguru import logger

# Inisialisasi pool koneksi Redis menggunakan URL dari file .env
# decode_responses=True otomatis mengubah byte-string Redis menjadi String Python biasa
redis_client = redis.from_url(
    settings.REDIS_URL, 
    encoding="utf-8", 
    decode_responses=True
)

async def check_redis_connection():
    """
    Fungsi utilitas untuk mengecek apakah Redis hidup saat bot pertama kali menyala.
    """
    try:
        await redis_client.ping()
        logger.info("✅ Berhasil terhubung ke Redis Cache In-Memory")
        return True
    except Exception as e:
        logger.error(f"❌ Gagal terhubung ke Redis. Pastikan server Redis menyala! Error: {e}")
        return False
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker, declarative_base
from config.settings import settings

# 1. Membuat Engine Asinkron
# Echo=False agar terminal tidak spam log SQL. Ubah ke True jika sedang debugging error SQL.
engine = create_async_engine(
    settings.DATABASE_URL,
    echo=False,
    future=True,
    pool_size=5,
    max_overflow=10
)

# 2. Membuat Session Factory
# Expire_on_commit=False sangat penting di arsitektur asinkron agar objek tidak hilang setelah di-commit
AsyncSessionLocal = sessionmaker(
    bind=engine, 
    class_=AsyncSession, 
    expire_on_commit=False
)

# 3. Base Model
# Semua tabel database kita nanti wajib inherit (menurun) dari class Base ini
Base = declarative_base()

# 4. Dependency Injection (Untuk FastAPI)
# Fungsi ini akan menyuplai koneksi database yang aman untuk setiap request web/bot
async def get_db():
    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            # Memastikan koneksi selalu ditutup (dikembalikan ke pool) walau terjadi error
            await session.close()
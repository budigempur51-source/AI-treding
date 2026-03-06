import MetaTrader5 as mt5
import pandas as pd
import asyncio
from loguru import logger
from config.settings import settings

class MT5Feeder:
    def __init__(self):
        self.connected = False

    async def connect(self) -> bool:
        """
        Inisialisasi koneksi ke MetaTrader 5 menggunakan metode 'Attach/Hijack'.
        """
        logger.info("Menghubungkan ke terminal MetaTrader 5 (Mode Attach)...")
        
        # 1. Inisialisasi kosong (mengaitkan ke MT5 yang sedang terbuka di layar)
        initialized = await asyncio.to_thread(mt5.initialize)
        if not initialized:
            logger.error("❌ Gagal inisialisasi MT5. Pastikan aplikasi MT5 terbuka di layar!")
            return False

        # 2. Pengecekan Akun (Pastikan tidak salah kamar seperti kejadian tadi)
        account_info = await asyncio.to_thread(mt5.account_info)
        if account_info is None or account_info.login != settings.MT5_LOGIN:
            logger.warning(f"Akun tidak sesuai. Memaksa pindah login ke {settings.MT5_LOGIN}...")
            # Pindah login secara programatis
            login_success = await asyncio.to_thread(
                mt5.login,
                login=settings.MT5_LOGIN,
                password=settings.MT5_PASSWORD,
                server=settings.MT5_SERVER
            )
            if not login_success:
                logger.error("❌ Gagal login paksa. Cek password/server di .env!")
                return False

        # Ambil ulang data akun setelah dipastikan benar
        account_info = await asyncio.to_thread(mt5.account_info)

        # 3. Validasi & Tampilkan Symbol XAUUSD
        symbol_info = await asyncio.to_thread(mt5.symbol_info, settings.TARGET_SYMBOL)
        if symbol_info is None:
            logger.error(f"❌ Symbol {settings.TARGET_SYMBOL} tidak ditemukan di broker!")
            await self.disconnect()
            return False

        if not symbol_info.visible:
            logger.info(f"Menambahkan {settings.TARGET_SYMBOL} ke Market Watch...")
            await asyncio.to_thread(mt5.symbol_select, settings.TARGET_SYMBOL, True)

        logger.info(f"✅ Berhasil login! Akun: {settings.MT5_LOGIN} | Saldo: {account_info.balance}")
        self.connected = True
        return True

    async def disconnect(self):
        """Mematikan koneksi MT5 dengan aman."""
        if self.connected:
            await asyncio.to_thread(mt5.shutdown)
            logger.info("🔌 Koneksi MetaTrader 5 diputus secara aman.")
            self.connected = False

    async def fetch_historical_candles(self, timeframe: int, count: int = 200) -> pd.DataFrame:
        """Mengambil data candlestick historis untuk AI dan Indikator."""
        if not self.connected:
            success = await self.connect()
            if not success:
                return pd.DataFrame()

        # Ambil data harga
        rates = await asyncio.to_thread(
            mt5.copy_rates_from_pos,
            settings.TARGET_SYMBOL,
            timeframe,
            0,
            count
        )

        if rates is None or len(rates) == 0:
            logger.error(f"❌ Gagal menarik data candle untuk {settings.TARGET_SYMBOL}.")
            return pd.DataFrame()

        # Konversi ke Pandas DataFrame yang rapi
        df = pd.DataFrame(rates)
        df['time'] = pd.to_datetime(df['time'], unit='s')
        
        return df[['time', 'open', 'high', 'low', 'close', 'tick_volume', 'real_volume']]

# Singleton instance
mt5_feeder = MT5Feeder()
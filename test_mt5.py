import asyncio
import MetaTrader5 as mt5
from loguru import logger
from engine.data_feeder.mt5_feeder import mt5_feeder

async def run_test():
    logger.info("Mulai Testing Konektor MT5...")
    
    # 1. Tes Koneksi Login
    is_connected = await mt5_feeder.connect()
    if not is_connected:
        logger.error("Tes Berhenti: Gagal terhubung ke MT5.")
        return

    # 2. Tes Tarik Data Candle H4 (4 Jam)
    logger.info("Mencoba menarik 10 candle H4 terakhir untuk XAUUSD...")
    # mt5.TIMEFRAME_H4 adalah konstanta bawaan MetaTrader5
    df = await mt5_feeder.fetch_historical_candles(timeframe=mt5.TIMEFRAME_H4, count=10)
    
    if df.empty:
        logger.error("Tes Gagal: DataFrame kosong, tidak ada data yang ditarik.")
    else:
        logger.info("✅ Tes Sukses! Berikut adalah 5 data candle terakhir:")
        # Tampilkan 5 baris terakhir dari DataFrame
        print(df.tail(5).to_string(index=False))

    # 3. Putus Koneksi
    await mt5_feeder.disconnect()

if __name__ == "__main__":
    # Menjalankan fungsi asinkron di Python
    asyncio.run(run_test())
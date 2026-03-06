import asyncio
import MetaTrader5 as mt5
from loguru import logger
from engine.data_feeder.mt5_feeder import mt5_feeder
from engine.risk_manager.risk_calculator import risk_manager

async def run_test():
    logger.info("Mulai Testing Risk Manager (Matematika Bot)...")
    
    # 1. Pastikan terhubung
    is_connected = await mt5_feeder.connect()
    if not is_connected:
        return

    # 2. Tarik minimal 20 candle H4 untuk bisa menghitung ATR(14)
    df = await mt5_feeder.fetch_historical_candles(timeframe=mt5.TIMEFRAME_H4, count=20)
    
    if df.empty:
        logger.error("Data kosong.")
        return

    # 3. Simulasi jika bot AI memutuskan untuk BUY XAUUSD sekarang
    current_price = df['close'].iloc[-1]
    logger.info(f"Simulasi Sinyal BUY pada harga: {current_price}")
    
    trade_params = risk_manager.calculate_trade_parameters(
        df=df, 
        entry_price=current_price, 
        order_type=mt5.ORDER_TYPE_BUY
    )

    if trade_params:
        print("\n==========================================")
        print("✅ HASIL KALKULASI RISK MANAGEMENT")
        print("==========================================")
        print(f"Harga Entry   : {current_price}")
        print(f"Harga SL      : {trade_params['sl_price']}")
        print(f"Harga TP      : {trade_params['tp_price']}")
        print(f"Ukuran Lot    : {trade_params['lot_size']} LOT")
        print("==========================================\n")

    await mt5_feeder.disconnect()

if __name__ == "__main__":
    asyncio.run(run_test())
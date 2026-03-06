import asyncio
import MetaTrader5 as mt5
from loguru import logger

from engine.data_feeder.mt5_feeder import mt5_feeder
from engine.risk_manager.risk_calculator import risk_manager
from engine.ai_brain.llm_client import ai_brain
from engine.executor.mt5_executor import executor

async def run_test():
    print("==================================================")
    print("🚀 MEMULAI TES INTEGRASI TOTAL (AI SWING BOT)")
    print("==================================================")
    
    # 1. KONEKSI
    if not await mt5_feeder.connect(): return
    
    # Kita beri jeda 2 detik agar MT5 server Exness sempat memuat saldo IDR kamu
    logger.info("Menunggu 2 detik sinkronisasi data broker...")
    await asyncio.sleep(2) 

    # 2. TARIK DATA
    df = await mt5_feeder.fetch_historical_candles(timeframe=mt5.TIMEFRAME_H4, count=20)
    if df.empty: return
    current_price = df['close'].iloc[-1]
    atr = risk_manager.calculate_atr(df)

    # 3. ANALISIS AI
    ai_decision = await ai_brain.analyze_market(df, current_price, atr)
    action = ai_decision.get("keputusan")
    
    if action not in ["BUY", "SELL"]:
        logger.warning(f"AI memutuskan untuk {action}. Tidak ada eksekusi order.")
        await mt5_feeder.disconnect()
        return

    # 4. MANAJEMEN RISIKO (Hitung Lot, SL, TP)
    mt5_action = mt5.ORDER_TYPE_BUY if action == "BUY" else mt5.ORDER_TYPE_SELL
    trade_params = risk_manager.calculate_trade_parameters(df, current_price, mt5_action)
    
    if not trade_params:
        logger.error("Gagal menghitung parameter risiko. Eksekusi dibatalkan.")
        await mt5_feeder.disconnect()
        return

    lot_size = trade_params["lot_size"]
    sl_price = trade_params["sl_price"]
    tp_price = trade_params["tp_price"]

    # 5. EKSEKUSI BROKER
    print("\n--------------------------------------------------")
    logger.warning("⚠️ MENGIRIM PERINTAH TRADING KE BROKER DALAM 3 DETIK...")
    await asyncio.sleep(3)
    
    trade_result = await executor.execute_trade(
        action=action, 
        lot_size=lot_size, 
        sl_price=sl_price, 
        tp_price=tp_price
    )

    if trade_result:
        print("==================================================")
        print("🎉 TRADE BERHASIL DIBUKA OLEH AI!")
        print(f"Ticket : {trade_result['ticket']}")
        print(f"Arah   : {trade_result['action']}")
        print(f"Harga  : {trade_result['price']}")
        print(f"Lot    : {trade_result['volume']}")
        print(f"SL     : {trade_result['sl']}")
        print(f"TP     : {trade_result['tp']}")
        print("==================================================\n")
        print("👉 Silakan cek aplikasi MetaTrader 5 kamu sekarang!")

    await mt5_feeder.disconnect()

if __name__ == "__main__":
    asyncio.run(run_test())
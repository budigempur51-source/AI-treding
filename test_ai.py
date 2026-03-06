import asyncio
import MetaTrader5 as mt5
from loguru import logger

# Import komponen yang sudah kita buat
from engine.data_feeder.mt5_feeder import mt5_feeder
from engine.risk_manager.risk_calculator import risk_manager
from engine.ai_brain.llm_client import ai_brain

async def run_test():
    logger.info("Mulai Testing AI Brain (Mega LLM)...")
    
    # 1. Hubungkan ke MT5
    if not await mt5_feeder.connect():
        return

    # 2. Ambil data asli dari pasar
    df = await mt5_feeder.fetch_historical_candles(timeframe=mt5.TIMEFRAME_H4, count=20)
    if df.empty:
        return

    # 3. Hitung indikator dasar
    current_price = df['close'].iloc[-1]
    atr = risk_manager.calculate_atr(df)

    # 4. Lempar data ke Otak AI
    decision = await ai_brain.analyze_market(df=df, current_price=current_price, atr=atr)

    print("\n==========================================")
    print("🤖 HASIL ANALISIS MEGA LLM")
    print("==========================================")
    print(f"Keputusan Trading : {decision.get('keputusan')}")
    print(f"Tingkat Keyakinan : {decision.get('keyakinan')} %")
    print(f"Alasan Analisis   : {decision.get('alasan')}")
    print("==========================================\n")

    await mt5_feeder.disconnect()

if __name__ == "__main__":
    asyncio.run(run_test())
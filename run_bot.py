import asyncio
import MetaTrader5 as mt5
from loguru import logger

from engine.data_feeder.mt5_feeder import mt5_feeder
from engine.risk_manager.risk_calculator import risk_manager
from engine.ai_brain.llm_client import ai_brain
from engine.executor.mt5_executor import executor
from config.settings import settings

async def bot_loop():
    print("\n==================================================")
    print("🤖 AI SWING TRADING BOT (PRODUCTION MODE) AKTIF")
    print(f"📈 Target: {settings.TARGET_SYMBOL} | LLM: {settings.MEGA_MODEL}")
    print("==================================================\n")
    
    if not await mt5_feeder.connect():
        logger.error("Gagal koneksi awal ke MT5. Bot dihentikan.")
        return

    logger.info("Menunggu 2 detik untuk sinkronisasi data awal broker...")
    await asyncio.sleep(2)

    while True:
        try:
            # 1. CEK POSISI TERBUKA
            positions = await asyncio.to_thread(mt5.positions_get, symbol=settings.TARGET_SYMBOL, magic=executor.magic_number)
            
            # Tarik data ATR terbaru untuk kalkulasi Stop Plus atau Eksekusi baru
            df = await mt5_feeder.fetch_historical_candles(timeframe=mt5.TIMEFRAME_H4, count=20)
            if df.empty:
                await asyncio.sleep(60)
                continue
            
            current_atr = risk_manager.calculate_atr(df)

            if positions and len(positions) > 0:
                # JIKA ADA POSISI: Jangan open posisi baru. Fokus jaga gawang (Stop Plus).
                logger.info(f"👀 Memantau {len(positions)} posisi terbuka... Mengecek peluang Stop Plus (BEP).")
                await executor.manage_stop_plus(current_atr)
                
                # Tunggu 1 menit lalu cek lagi
                await asyncio.sleep(60)
                continue

            # =========================================================
            # JIKA TIDAK ADA POSISI: Saatnya mencari peluang baru
            # =========================================================
            logger.info("🔍 Tidak ada posisi terbuka. Menganalisis pasar H4...")
            current_price = df['close'].iloc[-1]

            # Tanya DeepSeek V3
            ai_decision = await ai_brain.analyze_market(df, current_price, current_atr)
            action = ai_decision.get("keputusan")
            
            if action in ["BUY", "SELL"]:
                logger.info(f"Sinyal AI: {action}. Menghitung Risk (IDR)...")
                
                # Hitung Lot, SL, TP
                mt5_action = mt5.ORDER_TYPE_BUY if action == "BUY" else mt5.ORDER_TYPE_SELL
                trade_params = risk_manager.calculate_trade_parameters(df, current_price, mt5_action)
                
                if trade_params:
                    # EKSEKUSI BROKER
                    await executor.execute_trade(
                        action=action, 
                        lot_size=trade_params["lot_size"], 
                        sl_price=trade_params["sl_price"], 
                        tp_price=trade_params["tp_price"]
                    )
            else:
                logger.info(f"AI Memutuskan: WAIT. Alasan: {ai_decision.get('alasan')}")

            # Jeda 5 menit sebelum AI menganalisis ulang pasar agar tidak boros kuota API
            logger.info("⏳ Menunggu 5 menit sebelum analisis berikutnya...")
            await asyncio.sleep(300) 

        except KeyboardInterrupt:
            logger.info("🛑 Bot dihentikan secara manual oleh pengguna.")
            break
        except Exception as e:
            logger.error(f"⚠️ Terjadi error di putaran loop: {e}. Bot akan mencoba lagi dalam 60 detik.")
            await asyncio.sleep(60)

    await mt5_feeder.disconnect()

if __name__ == "__main__":
    # Menjalankan loop abadi bot
    try:
        asyncio.run(bot_loop())
    except KeyboardInterrupt:
        print("\n🛑 Bot dimatikan.")
# File: run_bot.py
import asyncio
import MetaTrader5 as mt5
from loguru import logger

from engine.data_feeder.mt5_feeder import mt5_feeder
from engine.risk_manager.risk_calculator import risk_manager
from engine.ai_brain.llm_client import ai_brain
from engine.strategy.technical_analyzer import technical_analyzer
from engine.executor.mt5_executor import executor
from infrastructure.repository import log_repository
from config.settings import settings

async def bot_loop():
    print("\n==================================================")
    print("🤖 AI SWING TRADING BOT (ENTERPRISE CORE) AKTIF")
    print(f"📈 Target: {settings.TARGET_SYMBOL} | LLM: {settings.MEGA_MODEL}")
    print("🛡️ Fitur: Dual-Engine, Anti-Overtrade & Database Telemetry")
    print("==================================================\n")
    
    if not await mt5_feeder.connect():
        logger.error("Gagal koneksi awal ke MT5. Bot dihentikan.")
        return

    logger.info("Menunggu 2 detik untuk sinkronisasi data awal broker...")
    await asyncio.sleep(2)

    last_trade_candle_time = None

    while True:
        try:
            positions = await asyncio.to_thread(mt5.positions_get, symbol=settings.TARGET_SYMBOL, magic=executor.magic_number)
            
            df = await mt5_feeder.fetch_historical_candles(timeframe=mt5.TIMEFRAME_H4, count=250)
            if df.empty:
                await asyncio.sleep(60)
                continue
            
            current_atr = risk_manager.calculate_atr(df)
            current_candle_time = df['time'].iloc[-1]

            # FASE 1: DEFENSE
            if positions and len(positions) > 0:
                logger.info(f"👀 Memantau {len(positions)} posisi terbuka... Evaluasi Trailing/BEP.")
                await executor.manage_stop_plus(current_atr)
                await asyncio.sleep(300)
                continue

            # FASE 2: OFFENSE
            if last_trade_candle_time == current_candle_time:
                logger.warning(f"🔒 ANTI-OVERTRADE AKTIF: Menunggu candle H4 berikutnya...")
                await asyncio.sleep(300)
                continue

            logger.info(f"🔍 Menganalisis pasar H4 (Candle: {current_candle_time})...")
            current_price = df['close'].iloc[-1]

            # --- ANALISIS ---
            tech_decision = technical_analyzer.analyze(df)
            tech_action = tech_decision.get("keputusan")

            if tech_action not in ["BUY", "SELL"]:
                logger.info(f"⏳ Teknikal (WAIT): {tech_decision.get('alasan')} Menunggu 5 menit...")
                await asyncio.sleep(300)
                continue

            ai_response = await ai_brain.analyze_market(df, current_price, current_atr)
            ai_action = ai_response.get("keputusan")
            
            # --- PERSIAPAN TELEMETRI DATABASE ---
            log_data = {
                "symbol": settings.TARGET_SYMBOL,
                "tech_decision": tech_action,
                "ai_decision": ai_action,
                "ai_confidence": ai_response.get("keyakinan", 0),
                "ai_reason": ai_response.get("alasan", "No reason provided"),
                "action_taken": "WAIT",
                "status": "PENDING"
            }

            # --- KONSENSUS & EKSEKUSI ---
            if tech_action == ai_action:
                logger.info(f"🔥 KONSENSUS TERCAPAI! Teknikal & AI sepakat untuk {tech_action}.")
                log_data["action_taken"] = tech_action
                
                mt5_action = mt5.ORDER_TYPE_BUY if tech_action == "BUY" else mt5.ORDER_TYPE_SELL
                trade_params = risk_manager.calculate_trade_parameters(df, current_price, mt5_action)
                
                if trade_params:
                    trade_result = await executor.execute_trade(
                        action=tech_action, 
                        lot_size=trade_params["lot_size"], 
                        sl_price=trade_params["sl_price"], 
                        tp_price=trade_params["tp_price"]
                    )
                    
                    if trade_result:
                        last_trade_candle_time = current_candle_time
                        logger.success(f"🔐 Trade tereksekusi. Mengunci candle {current_candle_time}.")
                        
                        log_data["entry_price"] = trade_result["price"]
                        log_data["sl_price"] = trade_params["sl_price"]
                        log_data["tp_price"] = trade_params["tp_price"]
                        log_data["lot_size"] = trade_params["lot_size"]
                        log_data["status"] = "EXECUTED"
                    else:
                        log_data["status"] = "EXECUTION_FAILED"
                else:
                    logger.warning("⚠️ Trade dibatalkan oleh Risk Manager (Saldo tidak cukup/Lot di bawah limit).")
                    log_data["status"] = "REJECTED_BY_RISK"
            else:
                logger.warning(f"⚖️ DISONANSI: Teknikal ({tech_action}) vs AI ({ai_action}). Trade dibatalkan.")
                log_data["status"] = "DISONANSI"

            # 💾 SIMPAN KE DATABASE
            await log_repository.save_log(log_data)

            await asyncio.sleep(300) 

        except KeyboardInterrupt:
            logger.info("🛑 Bot dihentikan secara manual oleh pengguna.")
            break
        except Exception as e:
            logger.error(f"⚠️ Terjadi error kritis di loop utama: {e}. Retry dalam 60 detik.")
            await asyncio.sleep(60)

    await mt5_feeder.disconnect()

if __name__ == "__main__":
    try:
        asyncio.run(bot_loop())
    except KeyboardInterrupt:
        print("\n🛑 Bot dimatikan.")
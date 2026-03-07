# File: backtest_simulator.py
import asyncio
import MetaTrader5 as mt5
import pandas as pd
from loguru import logger
from datetime import datetime, timedelta

from config.settings import settings
from engine.strategy.technical_analyzer import technical_analyzer
from engine.ai_brain.llm_client import ai_brain
from engine.risk_manager.risk_calculator import risk_manager

# Matikan log yang bising selama backtest
logger.remove()
import sys
logger.add(sys.stderr, level="INFO")

class AITradingBacktester:
    def __init__(self, initial_balance=2500):
        self.initial_balance = initial_balance # 2500 USC (Modal Rp 400rb di Akun Cent)
        self.balance = initial_balance
        self.trades = []
        
        # Statistik
        self.win_count = 0
        self.loss_count = 0
        self.ai_correct = 0
        self.ai_wrong = 0
        
    async def run_simulation(self, timeframe=mt5.TIMEFRAME_M30, days_back=5):
        print("\n==================================================")
        print(f"🔬 MEMULAI BACKTEST AI QUANTS (XAUUSD | {days_back} HARI)")
        print(f"💰 Modal Awal (Cent): {self.initial_balance} USC")
        print("==================================================\n")

        if not mt5.initialize(login=settings.MT5_LOGIN, password=settings.MT5_PASSWORD, server=settings.MT5_SERVER):
            print("❌ Gagal koneksi ke MT5. Buka aplikasi MT5-mu!")
            return

        # Tarik data historis (Misal 5 hari ke belakang + 200 candle ekstra untuk buffer EMA)
        candles_needed = (days_back * 24 * 2) + 200 # Asumsi M30
        rates = mt5.copy_rates_from_pos(settings.TARGET_SYMBOL, timeframe, 0, candles_needed)
        
        if rates is None or len(rates) == 0:
            print("❌ Gagal menarik data historis. MT5 belum sinkron.")
            mt5.shutdown()
            return
            
        df_full = pd.DataFrame(rates)
        df_full['time'] = pd.to_datetime(df_full['time'], unit='s')
        
        # Mulai simulasi dari data yang sudah punya cukup buffer EMA 200
        start_index = 250
        total_steps = len(df_full) - start_index
        
        print(f"📊 Total Candle untuk disimulasikan: {total_steps} (M30)")
        print("⏳ Memproses... (Ini akan memakan waktu karena memanggil API DeepSeek)\n")

        for i in range(start_index, len(df_full)):
            # Potong dataframe seolah-olah kita berada di waktu 'i'
            current_df = df_full.iloc[:i+1].copy()
            current_candle = current_df.iloc[-1]
            current_time = current_candle['time']
            current_price = current_candle['close']
            
            # 1. Analisis Teknikal
            tech_decision = technical_analyzer.analyze(current_df).get("keputusan")
            
            # Jika teknikal WAIT, skip memanggil AI untuk hemat kuota API
            if tech_decision not in ["BUY", "SELL"]:
                continue
                
            print(f"[{current_time}] ⚙️ Teknikal melihat peluang {tech_decision}. Meminta opini AI...")
            
            # 2. Analisis AI
            current_atr = risk_manager.calculate_atr(current_df)
            ai_response = await ai_brain.analyze_market(current_df, current_price, current_atr)
            ai_decision = ai_response.get("keputusan")
            
            # 3. Konsensus & Simulasi Eksekusi
            if tech_decision == ai_decision:
                print(f"   🔥 KONSENSUS {tech_decision}! Membuka posisi virtual...")
                
                # Hitung SL TP
                mt5_action = mt5.ORDER_TYPE_BUY if tech_decision == "BUY" else mt5.ORDER_TYPE_SELL
                trade_params = risk_manager.calculate_trade_parameters(current_df, current_price, mt5_action)
                
                if not trade_params:
                    print("   ⚠️ Trade ditolak oleh Risk Manager (Margin tidak cukup).")
                    continue
                    
                sl_price = trade_params["sl_price"]
                tp_price = trade_params["tp_price"]
                
                # 4. Evaluasi Hasil Masa Depan (Melihat candle setelahnya untuk mengecek apakah kena TP atau SL)
                outcome, pnl = self._evaluate_future_candles(df_full.iloc[i+1:], current_price, sl_price, tp_price, tech_decision)
                
                self.balance += pnl
                self.trades.append({
                    "time": current_time, "action": tech_decision, 
                    "outcome": outcome, "pnl": pnl, "balance": self.balance
                })
                
                if outcome == "WIN":
                    self.win_count += 1
                    self.ai_correct += 1
                    print(f"   ✅ HASIL: WIN (+{pnl:.2f} USC). Saldo: {self.balance:.2f} USC")
                elif outcome == "LOSS":
                    self.loss_count += 1
                    self.ai_wrong += 1
                    print(f"   ❌ HASIL: LOSS ({pnl:.2f} USC). Saldo: {self.balance:.2f} USC")
                else:
                    print(f"   ⏳ HASIL: Menggantung (Belum kena SL/TP sampai data habis).")
                    
            else:
                print(f"   ⚖️ Disonansi (Teknikal: {tech_decision} vs AI: {ai_decision}). Trade dibatalkan.")

            # Jeda agar tidak terkena Rate Limit API DeepSeek
            await asyncio.sleep(2) 

        self._print_report()
        mt5.shutdown()

    def _evaluate_future_candles(self, future_df, entry, sl, tp, action):
        """Simulasi pergerakan harga ke depan untuk melihat apakah SL atau TP yang kena duluan."""
        for _, candle in future_df.iterrows():
            high = candle['high']
            low = candle['low']
            
            if action == "BUY":
                if low <= sl: return "LOSS", -abs(entry - sl) * 10 # Asumsi kasar PnL
                if high >= tp: return "WIN", abs(tp - entry) * 10
            elif action == "SELL":
                if high >= sl: return "LOSS", -abs(sl - entry) * 10
                if low <= tp: return "WIN", abs(entry - tp) * 10
                
        return "PENDING", 0

    def _print_report(self):
        total_trades = self.win_count + self.loss_count
        win_rate = (self.win_count / total_trades * 100) if total_trades > 0 else 0
        ai_accuracy = (self.ai_correct / (self.ai_correct + self.ai_wrong) * 100) if total_trades > 0 else 0
        profit_bersih = self.balance - self.initial_balance
        
        print("\n==================================================")
        print("📊 LAPORAN AKHIR BACKTEST (1 MINGGU TERAKHIR)")
        print("==================================================")
        print(f"💰 Saldo Awal   : {self.initial_balance:.2f} USC")
        print(f"💰 Saldo Akhir  : {self.balance:.2f} USC")
        print(f"📈 Profit Bersih: {profit_bersih:.2f} USC")
        print(f"🤝 Total Trade  : {total_trades} kali")
        print(f"🏆 Win Rate     : {win_rate:.1f}% ({self.win_count} Win / {self.loss_count} Loss)")
        print(f"🧠 Akurasi AI   : {ai_accuracy:.1f}%")
        print("==================================================\n")

if __name__ == "__main__":
    backtester = AITradingBacktester(initial_balance=2500)
    # Jalankan simulasi 5 hari ke belakang
    try:
        asyncio.run(backtester.run_simulation(days_back=5))
    except KeyboardInterrupt:
        print("\n🛑 Backtest dihentikan.")
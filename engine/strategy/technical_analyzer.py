# File: engine/strategy/technical_analyzer.py
import pandas as pd
import pandas_ta as ta
from loguru import logger

class TechnicalAnalyzer:
    def __init__(self):
        # Parameter Mean Reversion (Pembalikan Arah / Liquidity Sweep)
        self.bb_length = 20
        self.bb_std = 2.0
        self.rsi_period = 14

    def analyze(self, df: pd.DataFrame) -> dict:
        if df is None or len(df) < self.bb_length:
            return {"keputusan": "WAIT", "alasan": "Data tidak cukup."}

        df_ta = df.copy()
        
        # 1. Bollinger Bands (Mendeteksi harga yang keluar dari kewarasan)
        bb = df_ta.ta.bbands(length=self.bb_length, std=self.bb_std)
        if bb is not None and not bb.empty:
            # PERBAIKAN MUTLAK: Ambil 3 kolom utama dan paksa ganti namanya
            # Pandas-TA biasanya mengembalikan: BBL, BBM, BBU, BBB, BBP
            bb_core = bb.iloc[:, :3].copy()
            bb_core.columns = ['BB_LOWER', 'BB_MID', 'BB_UPPER']
            df_ta = pd.concat([df_ta, bb_core], axis=1)
            
        # 2. RSI (Mendeteksi kelelahan momentum)
        df_ta.ta.rsi(length=self.rsi_period, append=True)

        last_candle = df_ta.iloc[-1]
        close_price = last_candle['close']
        
        # Ambil nilai menggunakan nama yang sudah kita paksa
        bb_lower = last_candle.get('BB_LOWER')
        bb_upper = last_candle.get('BB_UPPER')
        rsi = last_candle.get(f'RSI_{self.rsi_period}')

        if pd.isna(bb_lower) or pd.isna(bb_upper) or pd.isna(rsi):
            return {"keputusan": "WAIT", "alasan": "Kalkulasi indikator menghasilkan NaN."}

        decision = "WAIT"
        reason = "Harga berada di tengah rentang wajar. Tidak ada anomali."

        # LOGIKA MEAN REVERSION (FADE THE MOVE)
        # Syarat BUY: Harga anjlok menembus batas Bawah BB (Overshoot), dan RSI sangat Oversold (<30)
        if (close_price < bb_lower) and (rsi < 30):
            decision = "BUY"
            reason = f"Liquidity Sweep Bawah: Harga menembus Lower BB ({bb_lower:.2f}) dengan RSI Ekstrem ({rsi:.1f}). Potensi Rebound."
            
        # Syarat SELL: Harga meroket menembus batas Atas BB (Overshoot), dan RSI sangat Overbought (>70)
        elif (close_price > bb_upper) and (rsi > 70):
            decision = "SELL"
            reason = f"Liquidity Sweep Atas: Harga menembus Upper BB ({bb_upper:.2f}) dengan RSI Ekstrem ({rsi:.1f}). Potensi Koreksi."

        logger.info(f"⚙️ Analisis Teknikal: {decision} | Alasan: {reason}")
        return {"keputusan": decision, "alasan": reason}

# Singleton instance
technical_analyzer = TechnicalAnalyzer()
import pandas as pd
import pandas_ta as ta
import MetaTrader5 as mt5
from loguru import logger
from config.settings import settings

class RiskManager:
    def __init__(self):
        self.risk_percent = settings.MAX_RISK_PER_TRADE_PERCENT
        self.sl_multiplier = settings.ATR_SL_MULTIPLIER
        self.tp_multiplier = settings.ATR_TP_MULTIPLIER

    def calculate_atr(self, df: pd.DataFrame, period: int = 14) -> float:
        """Menghitung nilai ATR (Average True Range) untuk mendeteksi volatilitas pasar."""
        if df is None or len(df) < period:
            logger.error("Data candle tidak cukup untuk menghitung ATR (Minimal 14 candle)")
            return 0.0
        
        # Hitung ATR menggunakan library pandas-ta
        df.ta.atr(length=period, append=True)
        atr_col_name = f"ATRr_{period}"
        
        if atr_col_name not in df.columns:
            logger.error("Gagal menghitung ATR dari DataFrame.")
            return 0.0
            
        # Ambil nilai ATR paling terakhir (candle yang baru saja ditutup)
        current_atr = df[atr_col_name].iloc[-1]
        return float(current_atr)

    def calculate_trade_parameters(self, df: pd.DataFrame, entry_price: float, order_type: int) -> dict:
        """
        Master Formula Anti-Bangkrut:
        Menghitung SL, TP, dan Lot Size dinamis berdasarkan Saldo IDR dan Volatilitas XAUUSD.
        order_type: mt5.ORDER_TYPE_BUY atau mt5.ORDER_TYPE_SELL
        """
        atr_value = self.calculate_atr(df)
        if atr_value == 0.0:
            return None

        # 1. Hitung Jarak SL dan TP secara dinamis
        sl_distance = atr_value * self.sl_multiplier
        tp_distance = atr_value * self.tp_multiplier

        # 2. Tentukan Titik Harga SL dan TP
        if order_type == mt5.ORDER_TYPE_BUY:
            sl_price = entry_price - sl_distance
            tp_price = entry_price + tp_distance
        elif order_type == mt5.ORDER_TYPE_SELL:
            sl_price = entry_price + sl_distance
            tp_price = entry_price - tp_distance
        else:
            return None

        # 3. Ambil Konteks Broker (Krusial untuk Akun IDR)
        account_info = mt5.account_info()
        symbol_info = mt5.symbol_info(settings.TARGET_SYMBOL)

        if account_info is None or symbol_info is None:
            logger.error("Gagal membaca akun atau symbol dari MetaTrader 5.")
            return None

        # Berapa nominal Rupiah yang siap kita korbankan (1% dari balance)
        balance = account_info.balance
        risk_amount_idr = balance * (self.risk_percent / 100.0)

        # --- RUMUS LOT DINAMIS ---
        # tick_size  = 0.01 (Pergerakan terkecil emas)
        # tick_value = Nilai uang dari 1 tick jika kita buka 1 lot standar (dalam IDR)
        tick_size = symbol_info.trade_tick_size
        tick_value = symbol_info.trade_tick_value

        if tick_size == 0 or tick_value == 0:
            logger.error("Tick value dari broker nol, tidak bisa menghitung Lot dengan aman.")
            return None

        # Berapa "tick/poin" jarak dari harga Entry ke Stop Loss?
        sl_ticks = sl_distance / tick_size
        
        # Berapa kerugian dalam IDR jika kena SL dengan ukuran 1 Lot Penuh?
        loss_per_one_lot = sl_ticks * tick_value

        # Menentukan Lot yang pas agar kerugian sama dengan batas toleransi risk_amount_idr kita
        raw_lot = risk_amount_idr / loss_per_one_lot if loss_per_one_lot > 0 else 0

        # Normalisasi Lot sesuai aturan broker (agar order tidak ditolak server)
        min_lot = symbol_info.volume_min
        max_lot = symbol_info.volume_max
        lot_step = symbol_info.volume_step

        # Bulatkan ke kelipatan terdekat (misal kelipatan 0.01)
        final_lot = round(raw_lot / lot_step) * lot_step
        
        # Pastikan tidak melanggar batas minim/maksimal broker
        final_lot = max(min_lot, min(final_lot, max_lot))

        # Format harga agar digit di belakang koma sesuai dengan aturan broker
        sl_price = round(sl_price, symbol_info.digits)
        tp_price = round(tp_price, symbol_info.digits)

        logger.info(f"📊 Toleransi Risiko : {self.risk_percent}% = Rp{risk_amount_idr:,.2f}")
        logger.info(f"📏 ATR: {atr_value:.4f} | Jarak SL: {sl_distance:.4f} | Jarak TP: {tp_distance:.4f}")
        logger.info(f"🛒 Lot Aman       : {final_lot} (Raw: {raw_lot:.4f})")

        return {
            "atr": atr_value,
            "sl_price": sl_price,
            "tp_price": tp_price,
            "lot_size": round(final_lot, 2),
            "risk_amount_idr": risk_amount_idr
        }

# Singleton instance
risk_manager = RiskManager()
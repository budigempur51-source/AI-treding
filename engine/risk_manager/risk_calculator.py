# File: engine/risk_manager/risk_calculator.py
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
        if df is None or len(df) < period:
            logger.error("Data candle tidak cukup untuk menghitung ATR (Minimal 14 candle)")
            return 0.0
        
        df_copy = df.copy()
        df_copy.ta.atr(length=period, append=True)
        atr_col_name = f"ATRr_{period}"
        
        if atr_col_name not in df_copy.columns:
            logger.error("Gagal menghitung ATR dari DataFrame.")
            return 0.0
            
        current_atr = df_copy[atr_col_name].iloc[-1]
        return float(current_atr)

    def calculate_trade_parameters(self, df: pd.DataFrame, entry_price: float, order_type: int) -> dict:
        atr_value = self.calculate_atr(df)
        if atr_value == 0.0:
            return None

        # 1. Jarak SL dan TP dinamis
        sl_distance = atr_value * self.sl_multiplier
        tp_distance = atr_value * self.tp_multiplier

        if order_type == mt5.ORDER_TYPE_BUY:
            sl_price = entry_price - sl_distance
            tp_price = entry_price + tp_distance
        elif order_type == mt5.ORDER_TYPE_SELL:
            sl_price = entry_price + sl_distance
            tp_price = entry_price - tp_distance
        else:
            return None

        account_info = mt5.account_info()
        symbol_info = mt5.symbol_info(settings.TARGET_SYMBOL)

        if account_info is None or symbol_info is None:
            logger.error("Gagal membaca akun atau symbol dari MetaTrader 5.")
            return None

        # 2. Kalkulasi Batas Toleransi IDR
        balance = account_info.balance
        risk_amount_idr = balance * (self.risk_percent / 100.0)

        tick_size = symbol_info.trade_tick_size
        tick_value = symbol_info.trade_tick_value

        if tick_size == 0 or tick_value == 0:
            logger.error("Tick value dari broker nol.")
            return None

        sl_ticks = sl_distance / tick_size
        loss_per_one_lot = sl_ticks * tick_value

        # 3. Kalkulasi Lot Presisi
        raw_lot = risk_amount_idr / loss_per_one_lot if loss_per_one_lot > 0 else 0
        min_lot = symbol_info.volume_min
        max_lot = symbol_info.volume_max
        lot_step = symbol_info.volume_step

        final_lot = round(raw_lot / lot_step) * lot_step
        
        # ⚠️ VETO KEAMANAN SALDO (SANGAT KRUSIAL) ⚠️
        if final_lot < min_lot:
            logger.error(f"⛔ TRADE DITOLAK! Saldo tidak kuat. Lot ideal {raw_lot:.4f} di bawah batas minimum broker ({min_lot}). Memaksa buka posisi akan melanggar aturan {self.risk_percent}% risiko.")
            return None

        final_lot = min(final_lot, max_lot)

        sl_price = round(sl_price, symbol_info.digits)
        tp_price = round(tp_price, symbol_info.digits)

        logger.info(f"📊 Risk Limit: Rp{risk_amount_idr:,.2f} ({self.risk_percent}% dari Saldo)")
        logger.info(f"⚖️ Lot Dihitung: {final_lot} (SL: {sl_price}, TP: {tp_price})")

        return {
            "atr": atr_value,
            "sl_price": sl_price,
            "tp_price": tp_price,
            "lot_size": round(final_lot, 2),
            "risk_amount_idr": risk_amount_idr
        }

# Singleton instance
risk_manager = RiskManager()
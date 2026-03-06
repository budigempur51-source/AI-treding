import MetaTrader5 as mt5
import asyncio
from loguru import logger
from config.settings import settings

class MT5Executor:
    def __init__(self):
        self.magic_number = 20260306 

    async def execute_trade(self, action: str, lot_size: float, sl_price: float, tp_price: float) -> dict:
        if lot_size <= 0: return None
        symbol = settings.TARGET_SYMBOL
        
        tick = await asyncio.to_thread(mt5.symbol_info_tick, symbol)
        if tick is None: return None

        order_type = mt5.ORDER_TYPE_BUY if action == "BUY" else mt5.ORDER_TYPE_SELL
        price = tick.ask if action == "BUY" else tick.bid

        # TAHAP 1: BUKA POSISI TANPA SL/TP (Mengakali Market Execution Exness)
        request_open = {
            "action": mt5.TRADE_ACTION_DEAL,
            "symbol": symbol,
            "volume": float(lot_size),
            "type": order_type,
            "price": float(price),
            "sl": 0.0, # Kosongkan dulu
            "tp": 0.0, # Kosongkan dulu
            "deviation": 20,
            "magic": self.magic_number,
            "comment": "AI Swing Bot",
            "type_time": mt5.ORDER_TIME_GTC,
            "type_filling": mt5.ORDER_FILLING_IOC,
        }

        logger.info(f"🚀 Mengeksekusi {action} {lot_size} LOT...")
        result_open = await asyncio.to_thread(mt5.order_send, request_open)

        if result_open.retcode != mt5.TRADE_RETCODE_DONE:
            logger.error(f"❌ Order DITOLAK Broker! Retcode: {result_open.retcode}")
            return None

        ticket = result_open.order
        logger.info(f"✅ Posisi Terbuka! Ticket: {ticket}. Memasang SL & TP...")

        # TAHAP 2: MODIFY POSISI UNTUK MEMASANG SL & TP
        request_modify = {
            "action": mt5.TRADE_ACTION_SLTP,
            "position": ticket,
            "symbol": symbol,
            "sl": float(sl_price),
            "tp": float(tp_price)
        }
        
        result_modify = await asyncio.to_thread(mt5.order_send, request_modify)
        
        if result_modify.retcode != mt5.TRADE_RETCODE_DONE:
            logger.error(f"⚠️ Gagal memasang SL/TP otomatis! Retcode: {result_modify.retcode}. Mohon pasang manual di MT5.")
        else:
            logger.info("🛡️ SL dan TP berhasil dikunci di server broker!")

        return {"ticket": ticket, "action": action, "price": result_open.price, "sl": sl_price, "tp": tp_price}

    async def manage_stop_plus(self, atr: float):
        """
        Fitur STOP PLUS: Memindahkan Stop Loss ke Titik Entry jika sudah untung lumayan (1x ATR).
        Dijalankan setiap kali bot memonitor pasar.
        """
        symbol = settings.TARGET_SYMBOL
        positions = await asyncio.to_thread(mt5.positions_get, symbol=symbol, magic=self.magic_number)
        
        if positions is None or len(positions) == 0:
            return # Tidak ada posisi terbuka milik AI

        tick = await asyncio.to_thread(mt5.symbol_info_tick, symbol)
        if not tick: return

        for pos in positions:
            entry_price = pos.price_open
            current_sl = pos.sl
            current_tp = pos.tp
            
            # Jika SL sudah di atas/bawah entry (sudah break even), abaikan.
            if pos.type == mt5.ORDER_TYPE_BUY:
                if current_sl >= entry_price: continue
                # Jika harga jalan naik sejauh 1x ATR, pindahkan SL ke Entry + sedikit profit (Stop Plus)
                if tick.bid >= (entry_price + atr):
                    new_sl = entry_price + 0.5 # Plus 0.5 poin untuk bayar komisi broker
                    await self._modify_sl(pos.ticket, symbol, new_sl, current_tp, "BUY")
                    
            elif pos.type == mt5.ORDER_TYPE_SELL:
                if current_sl > 0 and current_sl <= entry_price: continue
                # Jika harga jalan turun sejauh 1x ATR
                if tick.ask <= (entry_price - atr):
                    new_sl = entry_price - 0.5
                    await self._modify_sl(pos.ticket, symbol, new_sl, current_tp, "SELL")

    async def _modify_sl(self, ticket, symbol, new_sl, tp, trade_type):
        request = {
            "action": mt5.TRADE_ACTION_SLTP,
            "position": ticket,
            "symbol": symbol,
            "sl": float(new_sl),
            "tp": float(tp)
        }
        res = await asyncio.to_thread(mt5.order_send, request)
        if res.retcode == mt5.TRADE_RETCODE_DONE:
            logger.info(f"✨ STOP PLUS AKTIF! Posisi {trade_type} (Ticket {ticket}) sudah aman. SL dipindah ke {new_sl}")

# Singleton instance
executor = MT5Executor()
# File: engine/executor/mt5_executor.py
import MetaTrader5 as mt5
import asyncio
from loguru import logger
from config.settings import settings

class MT5Executor:
    def __init__(self):
        # Magic number idealnya ditarik ke settings.py, tapi kita pertahankan 
        # statis di sini agar tidak merusak konfigurasi lama kamu.
        self.magic_number = 20260306 

    async def execute_trade(self, action: str, lot_size: float, sl_price: float, tp_price: float) -> dict:
        if lot_size <= 0: return None
        symbol = settings.TARGET_SYMBOL
        
        tick = await asyncio.to_thread(mt5.symbol_info_tick, symbol)
        if tick is None: return None

        order_type = mt5.ORDER_TYPE_BUY if action == "BUY" else mt5.ORDER_TYPE_SELL
        price = tick.ask if action == "BUY" else tick.bid

        # TAHAP 1: BUKA POSISI TANPA SL/TP (Mengakali Market Execution broker ECN/STP)
        request_open = {
            "action": mt5.TRADE_ACTION_DEAL,
            "symbol": symbol,
            "volume": float(lot_size),
            "type": order_type,
            "price": float(price),
            "sl": 0.0,
            "tp": 0.0,
            "deviation": 20,
            "magic": self.magic_number,
            "comment": "AI Swing Bot",
            "type_time": mt5.ORDER_TIME_GTC,
            "type_filling": mt5.ORDER_FILLING_IOC,
        }

        logger.info(f"🚀 Mengeksekusi {action} {lot_size} LOT...")
        result_open = await asyncio.to_thread(mt5.order_send, request_open)

        if result_open.retcode != mt5.TRADE_RETCODE_DONE:
            logger.error(f"❌ Order DITOLAK Broker! Retcode: {result_open.retcode} - Cek margin atau parameter.")
            return None

        ticket = result_open.order
        logger.info(f"✅ Posisi Terbuka! Ticket: {ticket}. Memasang perlindungan (SL/TP)...")

        # TAHAP 2: MODIFY POSISI UNTUK KUNCI SL & TP
        request_modify = {
            "action": mt5.TRADE_ACTION_SLTP,
            "position": ticket,
            "symbol": symbol,
            "sl": float(sl_price),
            "tp": float(tp_price)
        }
        
        result_modify = await asyncio.to_thread(mt5.order_send, request_modify)
        
        if result_modify.retcode != mt5.TRADE_RETCODE_DONE:
            logger.error(f"⚠️ Gagal memasang SL/TP otomatis! Retcode: {result_modify.retcode}. PASANG MANUAL SEKARANG!")
        else:
            logger.info("🛡️ SL dan TP berhasil dikunci di server broker.")

        return {"ticket": ticket, "action": action, "price": result_open.price, "sl": sl_price, "tp": tp_price}

    async def manage_stop_plus(self, atr: float):
        """
        Ditingkatkan menjadi DYNAMIC TRAILING STOP.
        Tidak hanya Break-Even, tapi juga mengunci profit dinamis mengikuti tren.
        """
        symbol = settings.TARGET_SYMBOL
        positions = await asyncio.to_thread(mt5.positions_get, symbol=symbol, magic=self.magic_number)
        
        if positions is None or len(positions) == 0:
            return 

        tick = await asyncio.to_thread(mt5.symbol_info_tick, symbol)
        symbol_info = await asyncio.to_thread(mt5.symbol_info, symbol)
        
        if not tick or not symbol_info: 
            return

        # Parameter Dinamis
        bep_trigger = atr * 1.0           # Harga harus jalan 1 ATR agar Break Even aktif
        trailing_distance = atr * 1.5     # Jarak Trailing SL di belakang harga (Longgar agar tidak tersapu noise)
        min_step = atr * 0.1              # Cegah spam server: Hanya geser SL jika bedanya > 0.1 ATR
        commission_buffer = 0.5           # Buffer poin untuk bayar komisi broker (Break Even +)

        for pos in positions:
            entry_price = pos.price_open
            current_sl = pos.sl
            current_tp = pos.tp
            digits = symbol_info.digits
            
            if pos.type == mt5.ORDER_TYPE_BUY:
                floating_profit = tick.bid - entry_price
                
                # Fase 1: Break Even Protection
                if floating_profit >= bep_trigger and current_sl < entry_price:
                    new_sl = entry_price + commission_buffer
                    await self._modify_sl(pos.ticket, symbol, new_sl, current_tp, "🛡️ BEP (BUY)", digits)
                    continue
                
                # Fase 2: Dynamic Trailing Stop
                if floating_profit > bep_trigger:
                    potential_sl = tick.bid - trailing_distance
                    # Hanya geser maju jika SL baru mengunci lebih banyak profit secara signifikan
                    if potential_sl > current_sl and (potential_sl - current_sl) > min_step:
                        await self._modify_sl(pos.ticket, symbol, potential_sl, current_tp, "📈 TRAILING (BUY)", digits)

            elif pos.type == mt5.ORDER_TYPE_SELL:
                floating_profit = entry_price - tick.ask
                
                # Fase 1: Break Even Protection
                if floating_profit >= bep_trigger and (current_sl > entry_price or current_sl == 0):
                    new_sl = entry_price - commission_buffer
                    await self._modify_sl(pos.ticket, symbol, new_sl, current_tp, "🛡️ BEP (SELL)", digits)
                    continue
                
                # Fase 2: Dynamic Trailing Stop
                if floating_profit > bep_trigger:
                    potential_sl = tick.ask + trailing_distance
                    # Hanya geser turun jika SL baru mengunci lebih banyak profit secara signifikan
                    if (potential_sl < current_sl or current_sl == 0) and (current_sl - potential_sl) > min_step:
                        await self._modify_sl(pos.ticket, symbol, potential_sl, current_tp, "📉 TRAILING (SELL)", digits)

    async def _modify_sl(self, ticket, symbol, new_sl, tp, action_name, digits):
        # Format angka desimal sesuai aturan ketat MT5
        new_sl = round(float(new_sl), digits)
        tp = round(float(tp), digits) if tp > 0 else 0.0

        request = {
            "action": mt5.TRADE_ACTION_SLTP,
            "position": ticket,
            "symbol": symbol,
            "sl": new_sl,
            "tp": tp
        }
        res = await asyncio.to_thread(mt5.order_send, request)
        if res.retcode == mt5.TRADE_RETCODE_DONE:
            logger.info(f"✨ {action_name} AKTIF! Posisi (Ticket {ticket}) SL digeser ke {new_sl}")
        else:
            logger.debug(f"⚠️ Gagal {action_name}. Retcode broker: {res.retcode}")

# Singleton instance
executor = MT5Executor()
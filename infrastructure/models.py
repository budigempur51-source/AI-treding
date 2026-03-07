# File: infrastructure/models.py
from sqlalchemy import Column, Integer, String, Float, DateTime, Text
from datetime import datetime
from infrastructure.database import Base

class TradeLog(Base):
    __tablename__ = "trade_logs"

    id = Column(Integer, primary_key=True, index=True)
    timestamp = Column(DateTime, default=datetime.utcnow)
    symbol = Column(String(20), index=True)
    
    # Rekaman Keputusan
    tech_decision = Column(String(10))  # BUY, SELL, WAIT
    ai_decision = Column(String(10))    # BUY, SELL, WAIT
    ai_confidence = Column(Integer)
    ai_reason = Column(Text)
    
    # Parameter Eksekusi Aktual
    action_taken = Column(String(10))   # Apa yang akhirnya dilakukan sistem
    entry_price = Column(Float, nullable=True)
    sl_price = Column(Float, nullable=True)
    tp_price = Column(Float, nullable=True)
    lot_size = Column(Float, nullable=True)
    
    # Status Akhir dari putaran loop ini
    status = Column(String(50))         # EXECUTED, REJECTED_BY_RISK, DISONANSI, ERROR
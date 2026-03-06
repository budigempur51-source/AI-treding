import json
import re
from openai import AsyncOpenAI
from loguru import logger
from config.settings import settings
import pandas as pd

class AIBrain:
    def __init__(self):
        # Menyambungkan kembali ke API Mega LLM
        self.client = AsyncOpenAI(
            api_key=settings.MEGA_API_KEY,
            base_url=settings.MEGA_API_BASE
        )
        self.model = settings.MEGA_MODEL

    async def analyze_market(self, df: pd.DataFrame, current_price: float, atr: float) -> dict:
        logger.info(f"🧠 Meminta analisis dari AI ({self.model})...")

        # Ambil 5 candle terakhir
        recent_candles = df.tail(5)[['time', 'open', 'high', 'low', 'close']].to_dict(orient="records")
        for candle in recent_candles:
            candle['time'] = str(candle['time'])

        system_prompt = """
Anda adalah Senior Algorithmic Trader AI yang ahli dalam Swing Trading XAUUSD.
TUGAS: Analisis tren H4 dan berikan keputusan teknikal.

ATURAN MUTLAK:
Pesan Anda HANYA boleh berisi JSON murni tanpa teks pengantar apa pun.
Format Wajib:
{
  "keputusan": "BUY",
  "keyakinan": 85,
  "alasan": "Harga memantul dari support dinamis H4."
}
Keputusan HANYA boleh: BUY, SELL, atau WAIT.
"""

        user_prompt = f"""
Instrumen: {settings.TARGET_SYMBOL}
Harga Saat Ini: {current_price}
Volatilitas (ATR): {atr:.4f}

Data 5 Candle Terakhir (H4):
{json.dumps(recent_candles, indent=2)}

Berikan keputusan JSON Anda sekarang:
"""

        try:
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=0.1, 
                max_tokens=300
            )

            raw_content = response.choices[0].message.content
            
            if not raw_content:
                raise ValueError("Server LLM merespons dengan konten kosong.")
                
            raw_response = raw_content.strip()
            
            # PENGAMAN: Ekstrak JSON paksa menggunakan Regex
            json_match = re.search(r'\{.*\}', raw_response, re.DOTALL)
            if json_match:
                clean_json_str = json_match.group(0)
            else:
                raise ValueError(f"Tidak dapat menemukan format JSON dalam balasan: {raw_response}")

            ai_decision = json.loads(clean_json_str)
            
            if "keputusan" not in ai_decision or "keyakinan" not in ai_decision:
                raise ValueError("JSON tidak memiliki field 'keputusan' atau 'keyakinan'.")
                
            logger.info(f"💡 Keputusan AI: {ai_decision.get('keputusan')} | Keyakinan: {ai_decision.get('keyakinan')}%")
            return ai_decision

        except Exception as e:
            logger.error(f"❌ Gagal memproses balasan AI. Error: {e}")
            return {
                "keputusan": "WAIT",
                "keyakinan": 0,
                "alasan": f"Sistem Fallback: {str(e)}"
            }

ai_brain = AIBrain()
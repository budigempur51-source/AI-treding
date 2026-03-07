# File: engine/ai_brain/llm_client.py
import json
import re
from openai import AsyncOpenAI
from loguru import logger
from config.settings import settings
import pandas as pd
import pandas_ta as ta

class AIBrain:
    def __init__(self):
        self.client = AsyncOpenAI(
            api_key=settings.MEGA_API_KEY,
            base_url=settings.MEGA_API_BASE
        )
        self.model = settings.MEGA_MODEL

    async def analyze_market(self, df: pd.DataFrame, current_price: float, atr: float) -> dict:
        logger.info(f"🧠 Meminta analisis dari AI ({self.model}) dengan konteks Teknikal...")

        # 1. PERSIAPAN DATA: Hitung indikator agar AI tidak buta arah
        df_ta = df.copy()
        df_ta.ta.ema(length=50, append=True)
        df_ta.ta.ema(length=200, append=True)
        df_ta.ta.rsi(length=14, append=True)
        
        # Ambil data 5 candle terakhir
        recent_data = df_ta.tail(5).copy()
        recent_data['time'] = recent_data['time'].astype(str)
        
        # Filter kolom agar tidak membebani token LLM dan menghemat biaya API
        cols_to_keep = ['time', 'open', 'high', 'low', 'close', 'EMA_50', 'EMA_200', 'RSI_14']
        cols_available = [c for c in cols_to_keep if c in recent_data.columns]
        
        # Format ke List of Dictionaries yang mudah dibaca JSON
        # NaN diisi dengan 0 agar JSON tidak error
        recent_candles = recent_data[cols_available].fillna(0).to_dict(orient="records")

        # 2. PROMPT ENGINEERING KELAS QUANT
        system_prompt = """
Anda adalah Quantitative AI Trader tingkat lanjut yang ahli dalam Swing Trading instrumen XAUUSD.
TUGAS: Analisis data harga dan indikator teknikal H4, lalu berikan keputusan akhir.

ATURAN MUTLAK:
1. Pesan Anda HANYA boleh berisi JSON murni. Dilarang menggunakan teks pengantar atau markdown (```json).
2. Format Wajib:
{
  "keputusan": "BUY",
  "keyakinan": 85,
  "alasan": "Harga XAUUSD memantul dari EMA 200 dan RSI keluar dari oversold membentuk pola bullish engulfing."
}
3. Keputusan HANYA boleh bernilai: BUY, SELL, atau WAIT.
"""

        user_prompt = f"""
Instrumen: {settings.TARGET_SYMBOL}
Harga Saat Ini: {current_price}
Volatilitas (ATR): {atr:.4f}

Data 5 Candle Terakhir (H4) beserta Indikator Teknikal (EMA 50, EMA 200, RSI):
{json.dumps(recent_candles, indent=2)}

Berdasarkan pergerakan harga (*price action*) dan data indikator teknikal di atas, berikan keputusan JSON Anda sekarang:
"""

        try:
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=0.1, # Suhu rendah agar AI logis dan deterministik
                max_tokens=300
            )

            raw_content = response.choices[0].message.content
            if not raw_content:
                raise ValueError("Server LLM merespons dengan konten kosong.")
                
            # 3. PEMBERSIHAN JSON SUPER KETAT (ANTI-CRASH)
            clean_json_str = raw_content.strip()
            # Bersihkan markdown formatting yang sering dipakai LLM
            clean_json_str = re.sub(r'^```json\s*', '', clean_json_str)
            clean_json_str = re.sub(r'^```\s*', '', clean_json_str)
            clean_json_str = re.sub(r'\s*```$', '', clean_json_str)
            
            # Cari blok JSON menggunakan regex
            json_match = re.search(r'\{.*\}', clean_json_str, re.DOTALL)
            if json_match:
                clean_json_str = json_match.group(0)
            else:
                raise ValueError(f"Tidak dapat menemukan struktur JSON. Balasan mentah: {raw_content}")

            ai_decision = json.loads(clean_json_str)
            
            # Validasi key wajib
            if "keputusan" not in ai_decision or "keyakinan" not in ai_decision:
                raise ValueError("JSON tidak memiliki field 'keputusan' atau 'keyakinan'.")
                
            logger.info(f"💡 Keputusan AI: {ai_decision.get('keputusan')} | Keyakinan: {ai_decision.get('keyakinan')}% | Alasan: {ai_decision.get('alasan')}")
            return ai_decision

        except json.JSONDecodeError as e:
            logger.error(f"❌ Gagal mem-parsing JSON dari AI. Model berhalusinasi. Error: {e} | Teks: {raw_content}")
            return {"keputusan": "WAIT", "keyakinan": 0, "alasan": "Parsing JSON gagal."}
        except Exception as e:
            logger.error(f"❌ Gagal memproses balasan AI. Error: {e}")
            return {"keputusan": "WAIT", "keyakinan": 0, "alasan": f"Sistem Fallback: {str(e)}"}

# Singleton instance
ai_brain = AIBrain()
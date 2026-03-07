
# 📈 AI Quantitative Trading Engine (XAUUSD Focus)

![Python Version](https://img.shields.io/badge/Python-3.11%2B-blue?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.109%2B-009688?logo=fastapi&logoColor=white)
![MetaTrader 5](https://img.shields.io/badge/MetaTrader_5-Integration-black)
![AI Engine](https://img.shields.io/badge/AI_Engine-DeepSeek_V3-orange)
![Database](https://img.shields.io/badge/Database-PostgreSQL-336791?logo=postgresql&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-green)

Bot trading algoritmik tingkat lanjut (*Quantitative-Grade*) yang menggabungkan kepastian **Matematika Teknikal** dengan ketajaman analisis naratif dari **Artificial Intelligence (LLM)**. Dirancang khusus untuk menaklukkan volatilitas pair **XAUUSD (Gold)** menggunakan strategi *Mean Reversion / Liquidity Sweep* di timeframe M30/H1.

Dibangun dengan arsitektur *Separation of Concerns* yang asinkron, sistem ini memiliki lapisan pertahanan modal berlapis, telemetri database untuk audit keputusan AI, dan simulator backtest *walk-forward*.

---

## ✨ Fitur Kelas Enterprise (Core Features)

1. **Dual-Engine Confluence System (Sistem Veto Mutlak)**
   Bot tidak pernah mempercayai AI secara buta. Keputusan hanya dieksekusi jika **Mesin Matematika** (Indikator Teknikal) dan **Mesin AI** (DeepSeek V3) mencapai konsensus 100%. Jika terjadi disonansi (perbedaan pendapat), trade dibatalkan untuk melindungi modal.
2. **Mean Reversion & Liquidity Sweep Strategy**
   Meninggalkan strategi *Trend Following* yang rentan terhadap *whipsaw*. Bot ini menggunakan anomali **Bollinger Bands (Deviasi)** dan kelelahan momentum **RSI Ekstrem** untuk memukul balik harga saat institusi melakukan *Liquidity Sweep* di pucuk atau lembah pasar.
3. **Anti-Overtrade Memory Lock**
   Menghilangkan risiko *revenge trading* (balas dendam) dan kehancuran akun dalam satu *candle*. Jika bot telah mengeksekusi trade pada *candle* M30 saat ini, sistem akan mengunci diri (*state memory*) dan menolak masuk pasar lagi hingga *candle* baru terbentuk.
4. **Dynamic Trailing Stop berbasis Volatilitas (ATR)**
   Meninggalkan *Take Profit* yang kaku. Bot menggunakan pergerakan *Average True Range* (ATR) untuk menghitung jarak rasional, mengamankan modal di titik *Break-Even* (+komisi), lalu mengerek *Stop Loss* secara dinamis mengikuti arah tren untuk mengunci profit berlapis tanpa terkena *noise* pasar.
5. **Deterministic Risk Manager (Veto Saldo)**
   Kalkulasi lot otomatis berdasarkan nilai *tick* broker dan persentase risiko mutlak dari saldo riil. Jika jarak *Stop Loss* terlalu jauh akibat volatilitas gila dan lot minimum (0.01) melanggar batas risiko % modal Anda, bot akan menolak membuka posisi (Anti-Margin Call). Mendukung Akun Cent (USC) maupun IDR.
6. **Database Telemetry (PostgreSQL)**
   Setiap detak jantung sistem (Alasan AI, Tingkat Keyakinan, Keputusan Teknikal, dan Status Eksekusi) dicatat secara permanen ke dalam *database* PostgreSQL. Memungkinkan audit mendalam layaknya *Quant Desk* profesional.

---

## 🏗️ Arsitektur Sistem (Clean Architecture)

```text
ai-swing-xau/
├── app/                  # Layanan Web (FastAPI) untuk API Endpoint & Dashboard
├── config/               # Manajemen konfigurasi Environment terpusat (.env)
├── engine/               # 🧠 Jantung Mesin Trading Kuantitatif
│   ├── ai_brain/         # Injeksi prompt & integrasi LLM (DeepSeek V3) dengan parsing anti-crash
│   ├── data_feeder/      # Konektor MetaTrader 5 (Mode Attach Asinkron)
│   ├── executor/         # Eksekutor ECN (2-Step) & Pengawal Dynamic Trailing Stop 24/7
│   ├── risk_manager/     # Kalkulator ATR & pelindung batas risiko modal (Lot Sizing)
│   └── strategy/         # Mesin Matematika (Technical Analyzer: BBands & RSI)
├── infrastructure/       # 🗄️ Lapisan Persistensi Data
│   ├── database.py       # Engine asinkron SQLAlchemy
│   ├── models.py         # Skema tabel TradeLog
│   ├── repository.py     # Transaksi Insert/Update ke database
│   └── cache.py          # Koneksi Redis In-Memory
├── .env.example          # Template kredensial sistem
├── backtest_simulator.py # 🔬 Engine Walk-Forward Backtesting (Tanpa risiko uang asli)
├── docker-compose.yml    # Infrastruktur Instan (PostgreSQL & Redis)
├── init_db.py            # Skrip migrasi pembangun tabel database
├── main.py               # Entry point Web Server (API)
└── run_bot.py            # Entry point Core Trading Loop (24/7)

```

---

## 🚀 Panduan Instalasi & Eksekusi

### Prasyarat

1. OS Windows (Wajib untuk MetaTrader 5 Terminal).
2. Python 3.11+ terinstal.
3. Aplikasi Terminal MetaTrader 5 yang terhubung ke broker (Sangat direkomendasikan menggunakan **Akun Cent** untuk modal di bawah $1000).
4. **Docker Desktop** (Untuk menjalankan PostgreSQL & Redis).

### Langkah Instalasi

1. **Clone Repositori:**

```bash
git clone [https://github.com/username/ai-swing-xau.git](https://github.com/username/ai-swing-xau.git)
cd ai-swing-xau

```

2. **Aktifkan Virtual Environment & Instal Dependensi:**

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt

```

3. **Konfigurasi Environment:**
Duplikat file `.env.example` menjadi `.env`, lalu isi dengan kredensial MT5 Anda dan API Key Mega LLM.

```bash
cp .env.example .env

```

4. **Nyalakan Infrastruktur Database (Docker):**

```bash
docker-compose up -d

```

5. **Inisialisasi Tabel Database:**

```bash
python init_db.py

```

---

### 🕹️ Mode Operasi

Sistem ini memiliki 3 mode utama yang dapat dijalankan sesuai kebutuhan:

**1. Mode Backtest (Simulasi Sejarah)**
Wajib dijalankan sebelum mempertaruhkan uang sungguhan. Menguji *edge* strategi AI + Teknikal menggunakan data harga historis langsung dari MT5.

```bash
python backtest_simulator.py

```

**2. Mode Production (Core Trading Loop)**
Menjalankan mesin utama untuk menganalisis pasar secara *real-time*, mengeksekusi order, dan menjaga posisi menggunakan *Trailing Stop* 24/7.

```bash
python run_bot.py

```

**3. Mode Dashboard API (Web Server)**
Menjalankan *server* FastAPI untuk memonitor telemetri dan log sistem via HTTP/REST.

```bash
python main.py

```

---

## ⚠️ Peringatan Risiko Ekstrem (Disclaimer)

**SISTEM INI BUKAN NASIHAT KEUANGAN (NOT FINANCIAL ADVICE).**
Trading algoritmik di pasar XAUUSD membawa risiko kebangkrutan (*Margin Call*) yang sangat nyata, terutama jika menggunakan modal kecil di akun Standard. Algoritma ini dirancang dengan asumsi Anda memahami probabilitas, *Drawdown*, dan *Risk of Ruin*.

Pengembang (Developer) **TIDAK BERTANGGUNG JAWAB** atas hilangnya uang Anda. Wajib gunakan **Akun Demo** atau **Akun Cent** dengan modal yang siap Anda hilangkan sepenuhnya sebelum masuk ke *Live Market*. Tidak ada AI yang bisa memprediksi pasar 100%.

---

*Engineered with Logic, Math, and Strict Risk Control by Gempur Budi Anarki - 2026*

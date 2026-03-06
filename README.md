
# 📈 AI Swing Trading Bot (XAUUSD Focus)

![Python Version](https://img.shields.io/badge/Python-3.11%2B-blue?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.109%2B-009688?logo=fastapi&logoColor=white)
![MetaTrader 5](https://img.shields.io/badge/MetaTrader_5-Integration-black)
![AI Engine](https://img.shields.io/badge/AI_Engine-DeepSeek_V3-orange)
![License](https://img.shields.io/badge/License-MIT-green)

Bot trading algoritmik berbasis kecerdasan buatan (AI) tingkat lanjut yang dirancang secara khusus untuk melakukan **Swing Trading pada pair XAUUSD (Gold)**. 

Proyek ini dibangun dari nol dengan arsitektur *Enterprise-Grade* menggunakan Python (FastAPI), sistem antrean asinkron, dan arsitektur modular (*Separation of Concerns*). Berbeda dengan bot konvensional, bot ini kebal terhadap perbedaan mata uang dasar (mendukung penuh akun IDR) dan dilengkapi dengan manajemen risiko cerdas.

---

## ✨ Fitur Unggulan (Killer Features)

1. **Analisis Hibrida (AI + Teknikal)**: Menggabungkan indikator teknikal murni (ATR, Price Action) dengan *Large Language Models* (LLM) tingkat dewa seperti **DeepSeek V3** untuk menghasilkan output JSON yang presisi (Keputusan, Keyakinan, Alasan).
2. **Dynamic Risk Management (IDR Supported)**: Kalkulasi Lot secara otomatis berdasarkan persentase risiko saldo aktual (Maks 1%). Mendukung penuh akun dengan *base currency* IDR (Rupiah) tanpa menyebabkan *crash* atau *over-lotting*.
3. **Adaptive Stop Loss & Take Profit**: Menggunakan perhitungan *Average True Range* (ATR) multiplier untuk jarak SL dan TP yang menyesuaikan dengan tingkat volatilitas pasar.
4. **Two-Step Execution Mode**: Mendukung *Market Execution* broker ECN/STP (seperti Exness) dengan membuka posisi terlebih dahulu, lalu memasang SL/TP sepersekian detik kemudian secara asinkron.
5. **Stop Plus (Break Even Protection)**: Bot secara otomatis memantau posisi yang sedang *running profit*. Jika harga telah bergerak searah lebih dari 1x ATR, Stop Loss akan dipindahkan ke titik *Entry* (+komisi) untuk mengamankan modal (Rugi $0).

---

## 🏗️ Struktur Arsitektur (Clean Architecture)

Proyek ini dipecah ke dalam beberapa *domain* fungsional agar mudah dikembangkan (*scalable*):

```text
ai-swing-xau/
├── app/                  # Layanan Web (FastAPI) untuk API Endpoint & Dashboard
├── config/               # Pengaturan Environment sistem secara terpusat (Pydantic)
├── engine/               # 🧠 Jantung Mesin Trading
│   ├── ai_brain/         # Integrasi Asinkron dengan API LLM (Mega LLM / NVIDIA)
│   ├── data_feeder/      # Konektor MetaTrader 5 (MT5) Asinkron (Mode Attach)
│   ├── executor/         # Pengeksekusi Order & Sistem Stop Plus
│   └── risk_manager/     # Pengawal keamanan finansial (Kalkulator Lot, ATR)
├── infrastructure/       # Koneksi ke Database (PostgreSQL) & In-Memory Cache (Redis)
├── .env.example          # Template kredensial sistem
├── main.py               # Entry point FastAPI Web Server
├── run_bot.py            # Entry point Bot Utama (Looping 24/7)
└── requirements.txt      # Dependensi Python

```

---

## 🛠️ Tech Stack Utama

* **Core Language**: Python 3.11+
* **Web Framework**: FastAPI & Uvicorn (Asynchronous API)
* **Broker Integration**: MetaTrader 5 Python Library
* **AI Provider**: Mega LLM API (DeepSeek V3 / Qwen)
* **Data Processing**: Pandas, Pandas-TA
* **Infrastructure**: PostgreSQL, Redis (Siap untuk integrasi Celery Task Queue)

---

## 🚀 Panduan Instalasi & Eksekusi

### Prasyarat

1. OS Windows (Wajib untuk MetaTrader 5 Terminal).
2. Python 3.11+ terinstal.
3. Aplikasi Terminal MetaTrader 5 yang sudah terhubung ke broker (misal: Exness) dan sudah *login* ke akun aktif.

### Langkah Instalasi

1. Clone repositori ini:
```bash
git clone [https://github.com/username/ai-swing-xau.git](https://github.com/username/ai-swing-xau.git)
cd ai-swing-xau

```


2. Buat dan aktifkan Virtual Environment:
```bash
python -m venv venv
# Di Windows:
venv\Scripts\activate

```


3. Salin file environment dan sesuaikan isinya:
```bash
cp .env.example .env

```


*(Buka file `.env` dan masukkan nomor akun MT5, password, nama server, dan API Key AI Anda).*
4. Instal semua dependensi:
```bash
pip install -r requirements.txt

```



### Cara Menjalankan

Ada dua mode untuk menjalankan sistem ini:

**Mode 1: Menjalankan Web Server / API (FastAPI)**
Berguna untuk mengecek status kesehatan sistem dan menyediakan *endpoint* untuk *Dashboard Frontend* nantinya.

```bash
python main.py

```

**Mode 2: Menjalankan Mesin Utama Bot (Production Mode)**
Pastikan aplikasi MetaTrader 5 sedang terbuka di layar Anda. Perintah ini akan menjalankan *looping* abadi untuk menganalisis pasar H4, mengeksekusi order, dan memantau *Stop Plus*.

```bash
python run_bot.py

```

---

## ⚠️ Disclaimer (Peringatan Risiko)

**NOT FINANCIAL ADVICE.**
Bot ini dibuat untuk tujuan edukasi, penelitian, dan eksperimen algoritma. Perdagangan instrumen finansial dengan *leverage* (seperti Forex dan Gold) membawa tingkat risiko yang tinggi dan mungkin tidak cocok untuk semua investor.
Pengembang (Developer) **TIDAK BERTANGGUNG JAWAB** atas segala bentuk kerugian finansial yang terjadi akibat penggunaan *source code* ini. Sangat disarankan untuk menguji bot ini pada **Akun Demo** setidaknya selama 1-3 bulan sebelum menggunakannya di akun *Real*.

---

*Built with ❤️ and Logic by Gempur Budi Anarki (Tim Jam Terbang) - 2026*


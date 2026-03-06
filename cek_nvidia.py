import os
import requests
from dotenv import load_dotenv

# Load variabel dari file .env
load_dotenv()

API_KEY = os.getenv("NVIDIA_API_KEY")
URL = "https://integrate.api.nvidia.com/v1/chat/completions"

print("========================================")
print("🔍 BARE METAL DIAGNOSTIC NVIDIA API")
print("========================================")
print("Mengirim request ke server NVIDIA... (Maksimal tunggu 30 detik)")

headers = {
    "Authorization": f"Bearer {API_KEY}",
    "Accept": "application/json"
}

payload = {
    "model": "qwen/qwen3.5-397b-a17b",
    "messages": [
        {"role": "user", "content": "Katakan 'Halo, sistem NVIDIA NIM online dan siap digunakan!'"}
    ],
    "max_tokens": 100,
    "temperature": 0.1
}

try:
    # Kita set batas waktu maksimal 30 detik. Kalau lebih dari ini, langsung paksa putus.
    response = requests.post(URL, headers=headers, json=payload, timeout=30)
    
    if response.status_code == 200:
        print("✅ KONEKSI BERHASIL! Balasan AI:")
        print(response.json()['choices'][0]['message']['content'])
    else:
        print(f"❌ ERROR DARI SERVER NVIDIA (Kode {response.status_code}):")
        print(response.text)
except requests.exceptions.Timeout:
    print("❌ TIMEOUT: Server NVIDIA tidak membalas dalam 30 detik. Kemungkinan server mereka down atau diblokir oleh provider internetmu.")
except Exception as e:
    print("❌ GAGAL KONEKSI:", str(e))

print("========================================")
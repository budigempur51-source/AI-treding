import time
from openai import OpenAI

# ==============================
# KONFIGURASI
# ==============================

MEGA_API_KEY = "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"
MEGA_API_BASE = "https://integrate.api.nvidia.com/v1/chat/completions"

# ==============================
# INIT CLIENT
# ==============================

client = OpenAI(
    api_key=MEGA_API_KEY,
    base_url=MEGA_API_BASE
)

print("=" * 60)
print("MEGALLM MODEL ACCESS SCANNER")
print("=" * 60)
print(f"Server : {MEGA_API_BASE}")
print("-" * 60)

# ==============================
# AMBIL LIST MODEL
# ==============================

try:
    models = client.models.list()
except Exception as e:
    print("❌ GAGAL mengambil daftar model")
    print("Error:", e)
    exit()

print(f"Total model ditemukan: {len(models.data)}")
print("-" * 60)

working_models = []
locked_models = []
error_models = []

# ==============================
# TEST SETIAP MODEL
# ==============================

for m in models.data:

    model_name = m.id
    print(f"\n🔎 Testing model: {model_name}")

    try:
        response = client.chat.completions.create(
            model=model_name,
            messages=[
                {"role": "user", "content": "reply with word OK"}
            ],
            max_tokens=5,
            timeout=20
        )

        print("✅ AKTIF / BISA DIPAKAI")
        working_models.append(model_name)

    except Exception as e:

        error_text = str(e).lower()

        if "permission" in error_text or "unauthorized" in error_text:
            print("🔒 TERKUNCI")
            locked_models.append(model_name)

        elif "quota" in error_text or "billing" in error_text:
            print("💰 LIMIT / BUTUH BILLING")
            locked_models.append(model_name)

        else:
            print("❌ ERROR:", e)
            error_models.append(model_name)

    time.sleep(1)  # supaya tidak kena rate limit

# ==============================
# HASIL AKHIR
# ==============================

print("\n")
print("=" * 60)
print("MODEL YANG BISA DIPAKAI")
print("=" * 60)

for m in working_models:
    print("✅", m)

print("\n")
print("=" * 60)
print("MODEL TERKUNCI / LIMIT")
print("=" * 60)

for m in locked_models:
    print("🔒", m)

print("\n")
print("=" * 60)
print("MODEL ERROR")
print("=" * 60)

for m in error_models:
    print("❌", m)

print("\n")
print("=" * 60)
print("TOTAL")
print("=" * 60)

print("AKTIF :", len(working_models))
print("TERKUNCI :", len(locked_models))
print("ERROR :", len(error_models))
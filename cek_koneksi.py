import MetaTrader5 as mt5

print("========================================")
print("🔍 BARE METAL DIAGNOSTIC MT5 PYTHON")
print("========================================")

# Kita panggil initialize() KOSONG TANPA PARAMETER APA PUN.
# Ini akan memaksa Python mendeteksi MT5 mana pun yang sedang terbuka di layar.
if not mt5.initialize():
    print("❌ GAGAL TOTAL.")
    print("Alasan Error Code:", mt5.last_error())
    print("Solusi: Pastikan VS Code dan MT5 punya hak akses yang sama (Misal: sama-sama BUKAN administrator, atau sama-sama Run as Administrator).")
else:
    print("✅ BERHASIL TERHUBUNG KE MT5!")
    print("Sedang menarik data akun aktif...")
    
    account_info = mt5.account_info()
    if account_info != None:
        print(f"Login Akun : {account_info.login}")
        print(f"Broker     : {account_info.company}")
        print(f"Server     : {account_info.server}")
        print(f"Balance    : {account_info.balance}")
    else:
        print("Terkoneksi, tapi gagal membaca data akun.")
        
    mt5.shutdown()

print("========================================")
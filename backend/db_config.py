# /backend/db_config.py (YENİ VERSİYON)

import os
from dotenv import load_dotenv
import mysql.connector
from mysql.connector import pooling # Sadece Python'un kendi MySQL Connector'unu kullanıyoruz

load_dotenv()

# MySQL Pool ayarları
db_config = {
    'host': os.getenv('DB_HOST'),
    'user': os.getenv('DB_USER'),
    'password': os.getenv('DB_PASSWORD'),
    'database': os.getenv('DB_DATABASE'),
    'pool_size': 5 # 5 adet bağlantı hazır tutulur
}

# Global Bağlantı Havuzunu Oluşturma
try:
    db_pool = pooling.MySQLConnectionPool(**db_config)
    print("✅ Doğrudan MySQL Pool başarıyla oluşturuldu.")
except Exception as e:
    print(f"❌ Kritik Hata: MySQL sunucusuna bağlanılamadı. {e}")
    db_pool = None # Hata durumunda havuzu None yap

# Bu fonksiyon artık Flask'e bağımlı değil, sadece havuzu döndürüyor.
def get_db_pool():
    return db_pool
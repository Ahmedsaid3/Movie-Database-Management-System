from flask import Blueprint, jsonify, current_app

# 1. Blueprint oluşturulur
film_bp = Blueprint('films', __name__)

# 2. GET Tüm Filmler Rotası
@film_bp.route('/films', methods=['GET'])
def get_all_films():
    """Veritabanından tüm film kayıtlarını çeker."""

    # MySQL bağlantısını init_app ile oluşturduğumuz havuzdan alırız
    db_pool = current_app.extensions.get('mysqlpool')

    # Eğer henüz veritabanı bağlantısı kurulamadıysa (lokalde kapalıysa vb.)
    if not db_pool:
        # Geliştirme aşamasında geçici olarak boş veri döndürme
        return jsonify({
            "message": "Veritabanı bağlantısı kurulamadı. Lütfen sunucunuzu kontrol edin.",
            "data": []
        }), 503 # Service Unavailable

    try:
        with db_pool.get_conn() as conn:
            cursor = conn.cursor(dictionary=True)

            # SQL Sorgusu (Sizin tablonuza özgü)
            query = "SELECT film_id, title, year, imdb_rating FROM Film LIMIT 50;" 
            cursor.execute(query)
            films = cursor.fetchall()

            # Başarılı JSON yanıtı
            return jsonify(films)

    except Exception as e:
        # Veritabanı Hatası (Örn: Tablo henüz yoksa bu hataya düşer)
        print(f"SQL Hata Detayı: {e}")
        return jsonify({
            "error": "Veritabanı sorgusu başarısız oldu (Tablo var mı kontrol edin).", 
            "details": str(e)
        }), 500

# 3. GET ID ile Film Rotası (Opsiyonel ama önerilir)
@film_bp.route('/films/<int:film_id>', methods=['GET'])
def get_film_by_id(film_id):
    # Bu fonksiyon da yukarıdaki gibi veritabanından ID'ye göre tek bir film çeker.
    return jsonify({"film_id": film_id, "status": "Hazır (READ ID)"})
from flask import Blueprint, jsonify, current_app, request

# 1. Blueprint oluşturulur
film_bp = Blueprint('films', __name__)

# 2. Yardımcı Fonksiyon: Veritabanı Bağlantısı
def get_db_connection():
    db_pool = current_app.extensions.get('mysqlpool') or getattr(current_app, 'db_pool', None)
    if not db_pool:
        raise ConnectionError("Veritabanı bağlantısı kurulamadı. Lütfen sunucunuzu kontrol edin.")
    # mysql.connector.pooling.MySQLConnectionPool kullanıyorsak doğru method get_connection()
    return db_pool.get_connection()

# 3. GET Tüm Filmler Rotası
@film_bp.route('/films', methods=['GET'])
def get_all_films():
    """Veritabanından tüm film kayıtlarını çeker."""
    try:
        # Sayfalama için parametreler
        page = int(request.args.get('page', 1))  # Varsayılan olarak 1. sayfa
        size = int(request.args.get('size', 10))  # Varsayılan olarak 10 kayıt
        offset = (page - 1) * size

        # Veritabanı bağlantısı
        with get_db_connection() as conn:
            cursor = conn.cursor(dictionary=True)

            # SQL Sorgusu
            query = "SELECT film_id, title, year, imdb_rating FROM Film LIMIT %s OFFSET %s;"
            cursor.execute(query, (size, offset))
            films = cursor.fetchall()

            # Toplam kayıt sayısını öğrenmek için bir sorgu daha
            cursor.execute("SELECT COUNT(*) AS total FROM Film;")
            total = cursor.fetchone()['total']

            # JSON yanıtı
            return jsonify({
                "page": page,
                "size": size,
                "total": total,
                "data": films
            })

    except ConnectionError as e:
        return jsonify({"error": str(e)}), 503  # Service Unavailable
    except Exception as e:
        print(f"SQL Hata Detayı: {e}")
        return jsonify({
            "error": "Veritabanı sorgusu başarısız oldu.",
            "details": str(e)
        }), 500

# 4. GET ID ile Film Rotası
@film_bp.route('/films/<int:film_id>', methods=['GET'])
def get_film_by_id(film_id):
    """Belirli bir filmi ID'ye göre çeker."""
    try:
        # Veritabanı bağlantısı
        with get_db_connection() as conn:
            cursor = conn.cursor(dictionary=True)

            # SQL Sorgusu
            query = "SELECT film_id, title, year, imdb_rating FROM Film WHERE film_id = %s;"
            cursor.execute(query, (film_id,))
            film = cursor.fetchone()

            # Film bulunamadıysa
            if not film:
                return jsonify({"error": "Film bulunamadı."}), 404

            # JSON yanıtı
            return jsonify(film)

    except ConnectionError as e:
        return jsonify({"error": str(e)}), 503  # Service Unavailable
    except Exception as e:
        print(f"SQL Hata Detayı: {e}")
        return jsonify({
            "error": "Veritabanı sorgusu başarısız oldu.",
            "details": str(e)
        }), 500
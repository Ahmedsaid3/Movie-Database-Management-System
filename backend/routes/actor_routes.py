from flask import Blueprint, jsonify, current_app

# 1. Blueprint oluşturulur
actor_bp = Blueprint('actors', __name__)

# 2. GET Tüm Oyuncular Rotası
@actor_bp.route('/actors', methods=['GET'])
def get_all_actors():
    """Veritabanından tüm oyuncu kayıtlarını çeker."""

    # MySQL bağlantı havuzunu al
    db_pool = current_app.extensions.get('mysqlpool')

    if not db_pool:
        return jsonify({
            "message": "Veritabanı bağlantısı kurulamadı. Lütfen sunucunuzu kontrol edin.",
            "data": []
        }), 503  # Service Unavailable

    try:
        with db_pool.get_conn() as conn:
            cursor = conn.cursor(dictionary=True)

            # Actor tablosundaki bilgileri Country ile birlikte çekiyoruz
            query = """
                SELECT 
                    a.actor_id,
                    a.actor_name,
                    a.actor_birthdate,
                    a.actor_facebook_like,
                    c.country_code,
                    c.continent
                FROM Actor a
                JOIN Country c ON a.country_id = c.country_id
                ORDER BY a.actor_name
                LIMIT 50;
            """
            cursor.execute(query)
            actors = cursor.fetchall()

            return jsonify(actors)

    except Exception as e:
        print(f"SQL Hata Detayı: {e}")
        return jsonify({
            "error": "Veritabanı sorgusu başarısız oldu (Tablo var mı kontrol edin).",
            "details": str(e)
        }), 500


# 3. GET ID ile Oyuncu Rotası
@actor_bp.route('/actors/<int:actor_id>', methods=['GET'])
def get_actor_by_id(actor_id):
    """Belirli bir oyuncuyu ID'ye göre getirir."""

    db_pool = current_app.extensions.get('mysqlpool')

    if not db_pool:
        return jsonify({
            "message": "Veritabanı bağlantısı kurulamadı.",
            "data": None
        }), 503

    try:
        with db_pool.get_conn() as conn:
            cursor = conn.cursor(dictionary=True)

            # Tek bir oyuncu kaydını ülke bilgisiyle birlikte getir
            query = """
                SELECT 
                    a.actor_id,
                    a.actor_name,
                    a.actor_birthdate,
                    a.actor_facebook_like,
                    c.country_code,
                    c.continent
                FROM Actor a
                JOIN Country c ON a.country_id = c.country_id
                WHERE a.actor_id = %s;
            """
            cursor.execute(query, (actor_id,))
            actor = cursor.fetchone()

            if not actor:
                return jsonify({
                    "message": "Oyuncu bulunamadı.",
                    "actor_id": actor_id
                }), 404

            # (Opsiyonel) İlgili filmleri de döndürmek isterseniz:
            cursor.execute("""
                SELECT f.film_id, f.title, f.year, f.imdb_rating
                FROM Film f
                JOIN film_actor fa ON f.film_id = fa.film_id
                WHERE fa.actor_id = %s;
            """, (actor_id,))
            films = cursor.fetchall()

            # JSON çıktısını birleştir
            actor["films"] = films

            return jsonify(actor)

    except Exception as e:
        print(f"SQL Hata Detayı: {e}")
        return jsonify({
            "error": "Veritabanı sorgusu başarısız oldu.",
            "details": str(e)
        }), 500
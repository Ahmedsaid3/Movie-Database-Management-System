from flask import Blueprint, jsonify, current_app

# 1. Blueprint oluşturulur
director_bp = Blueprint('directors', __name__)

# 2. GET Tüm Yönetmenler Rotası
@director_bp.route('/directors', methods=['GET'])
def get_all_directors():
    """Veritabanından tüm yönetmen kayıtlarını çeker."""

    # MySQL bağlantısını init_app ile oluşturduğumuz havuzdan alırız
    db_pool = current_app.extensions.get('mysqlpool')

    if not db_pool:
        return jsonify({
            "message": "Veritabanı bağlantısı kurulamadı. Lütfen sunucunuzu kontrol edin.",
            "data": []
        }), 503  # Service Unavailable

    try:
        with db_pool.get_conn() as conn:
            cursor = conn.cursor(dictionary=True)

            # Director tablosundaki bilgileri çekiyoruz
            query = """
                SELECT 
                    d.director_id, 
                    d.director_name, 
                    d.director_birthdate, 
                    d.member_of_dca, 
                    c.country_name
                FROM Director d
                JOIN Country c ON d.country_id = c.country_id
                LIMIT 50;
            """
            cursor.execute(query)
            directors = cursor.fetchall()

            return jsonify(directors)

    except Exception as e:
        print(f"SQL Hata Detayı: {e}")
        return jsonify({
            "error": "Veritabanı sorgusu başarısız oldu (Tablo var mı kontrol edin).",
            "details": str(e)
        }), 500


# 3. GET ID ile Yönetmen Rotası
@director_bp.route('/directors/<int:director_id>', methods=['GET'])
def get_director_by_id(director_id):
    """Belirli bir yönetmeni ID'ye göre getirir."""

    db_pool = current_app.extensions.get('mysqlpool')

    if not db_pool:
        return jsonify({
            "message": "Veritabanı bağlantısı kurulamadı.",
            "data": None
        }), 503

    try:
        with db_pool.get_conn() as conn:
            cursor = conn.cursor(dictionary=True)

            query = """
                SELECT 
                    d.director_id, 
                    d.director_name, 
                    d.director_birthdate, 
                    d.member_of_dca, 
                    c.country_name
                FROM Director d
                JOIN Country c ON d.country_id = c.country_id
                WHERE d.director_id = %s;
            """
            cursor.execute(query, (director_id,))
            director = cursor.fetchone()

            if not director:
                return jsonify({
                    "message": "Yönetmen bulunamadı.",
                    "director_id": director_id
                }), 404

            return jsonify(director)

    except Exception as e:
        print(f"SQL Hata Detayı: {e}")
        return jsonify({
            "error": "Veritabanı sorgusu başarısız oldu.",
            "details": str(e)
        }), 500

from flask import Blueprint, jsonify, current_app

# 1. Blueprint oluşturulur
director_bp = Blueprint('directors', __name__)

# 2. GET Tüm Yönetmenler Rotası
# Backend: get_all_directors fonksiyonunu bununla değiştir

@director_bp.route('/directors', methods=['GET'])
def get_all_directors():
    """Veritabanından yönetmenleri ve çektikleri filmleri çeker."""

    db_pool = current_app.extensions.get('mysqlpool')

    if not db_pool:
        return jsonify({
            "message": "Veritabanı bağlantısı kurulamadı.",
            "data": []
        }), 503

    try:
        with db_pool.get_conn() as conn:
            cursor = conn.cursor(dictionary=True)

            # GÜNCELLENMİŞ SORGU
            # Mantık: Director -> director_film -> Film tablolarını birbirine bağlıyoruz.
            # GROUP_CONCAT: Bir yönetmenin birden fazla filmi varsa bunları virgülle yanyana yazar.
            query = """
                SELECT 
                    d.director_id, 
                    d.director_name, 
                    d.director_birthdate, 
                    d.member_of_dca, 
                    c.country_name,
                    GROUP_CONCAT(f.title SEPARATOR ', ') as movies
                FROM Director d
                LEFT JOIN Country c ON d.country_id = c.country_id
                LEFT JOIN director_film df ON d.director_id = df.director_id
                LEFT JOIN Film f ON df.film_id = f.film_id
                GROUP BY d.director_id
                LIMIT 50;
            """
            cursor.execute(query)
            directors = cursor.fetchall()

            return jsonify(directors)

    except Exception as e:
        print(f"SQL Hata Detayı: {e}")
        return jsonify({
            "error": "Veritabanı sorgusu başarısız oldu.",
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

from flask import Blueprint, jsonify, current_app

# 1. Blueprint oluşturulur
director_bp = Blueprint('directors', __name__)

# -----------------------------------------------------------
# TÜM YÖNETMENLERİ GETİR (FİLMLERİYLE BİRLİKTE)
# -----------------------------------------------------------
@director_bp.route('/directors', methods=['GET'])
def get_all_directors():
    """Veritabanından yönetmenleri ve çektikleri filmleri çeker."""

    # app.py içinde tanımladığın mysqlpool extension'ı çağırıyoruz
    db_pool = current_app.extensions.get('mysqlpool')

    if not db_pool:
        return jsonify({
            "message": "Veritabanı bağlantı havuzu bulunamadı.",
            "data": []
        }), 503

    try:
        with db_pool.get_conn() as conn:
            cursor = conn.cursor(dictionary=True)

            # DÜZELTİLMİŞ SORGU (Strict SQL Mode Uyumlu)
            # GROUP_CONCAT: Filmleri virgülle birleştirir.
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
                GROUP BY 
                    d.director_id, 
                    d.director_name, 
                    d.director_birthdate, 
                    d.member_of_dca, 
                    c.country_name
                ORDER BY d.director_id ASC;
            """
            cursor.execute(query)
            directors = cursor.fetchall()

            # JSON Serileştirme Hatasını Önlemek İçin Tarih Düzeltmesi
            for director in directors:
                if director['director_birthdate']:
                    director['director_birthdate'] = str(director['director_birthdate'])
            
            return jsonify(directors)

    except Exception as e:
        print(f"SQL Hata Detayı: {e}")
        return jsonify({
            "error": "Veritabanı sorgusu başarısız oldu.",
            "details": str(e)
        }), 500


# -----------------------------------------------------------
# TEK BİR YÖNETMENİ GETİR (ID İLE)
# -----------------------------------------------------------
@director_bp.route('/directors/<int:director_id>', methods=['GET'])
def get_director_by_id(director_id):
    """Belirli bir yönetmeni ID'ye göre getirir."""

    db_pool = current_app.extensions.get('mysqlpool')

    if not db_pool:
        return jsonify({"message": "Veritabanı bağlantısı yok."}), 503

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
                LEFT JOIN Country c ON d.country_id = c.country_id
                WHERE d.director_id = %s;
            """
            cursor.execute(query, (director_id,))
            director = cursor.fetchone()

            if not director:
                return jsonify({"message": "Yönetmen bulunamadı."}), 404

            # Tarih düzeltmesi
            if director['director_birthdate']:
                director['director_birthdate'] = str(director['director_birthdate'])

            return jsonify(director)

    except Exception as e:
        print(f"SQL Hata Detayı: {e}")
        return jsonify({"error": str(e)}), 500
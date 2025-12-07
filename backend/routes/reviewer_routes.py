from flask import Blueprint, jsonify, current_app, request

#1. Blueprint oluşturlur
reviewer_bp = Blueprint('reviewers', __name__)

# 2. Yardımcı Fonksiyon: Veritabanı Bağlantısı
def get_db_connection():
    """Veritabanı bağlantısını döndürür."""
    #MySQL bağlantısını init_app ile oluşturduğmuz havuzdan alırız
    db_pool = current_app.extensions.get('mysqlpool') or getattr(current_app, 'db_pool', None)
    if not db_pool:
        raise ConnectionError("Veritabanı bağlantısı kurulamadı. Lütfen sunucunuzu kontrol edin.")
    return db_pool.get_connection()

@reviewer_bp.route('/reviewers', methods=['GET'])
def get_all_reviewers():
    """Veritabanından tüm reviewers kayıtlarını çeker."""   
    try:
        # Sayfalama için parametreler
        page = int(request.args.get('page', 1))  # Varsayılan olarak 1. sayfa
        size = int(request.args.get('size', 10))  # Varsayılan olarak 10 kayıt
        offset = (page - 1) * size

        # Veritabanı bağlantısı
        with get_db_connection() as conn:
            cursor = conn.cursor(dictionary=True)

            query = "SELECT reviewer_id, gender, reviewer_birthdate, education_level FROM Reviewer LIMIT %s OFFSET %s;"
            cursor.execute(query, (size,offset))
            reviewers =cursor.fetchall()

            cursor.execute("SELECT COUNT(*) AS total FROM Reviewer;")
            total = cursor.fetchone()['total']

            return jsonify({
                "page": page,
                "size": size,
                "total": total,
                "data": reviewers
            })
        
    except ConnectionError as e:
        return jsonify({"error": str(e)}), 503 # service unavaliable
        
    except Exception as e:
        print(f"SQL Hata Detayı: {e}")
        return jsonify({
            "error": "Veritabani sorgusu basarisiz oldu.", 
            "details": str(e)
        }), 500
    
#4. GET ID ile reviewers rotası
@reviewer_bp.route('/reviewers/<int:reviewer_id>', methods=['GET'])
def get_reviewer_by_id(reviewer_id):
    """Belirli bir reviewers ID'ye bakarak getirir."""
    try:
        with get_db_connection() as conn:
            cursor = conn.cursor(dictionary=True)

            query = """
                    SELECT reviewer_id, gender, reviewer_birthdate, education_level FROM Reviewer  
                    WHERE reviewer_id = %s; 
                """
            cursor.execute(query, (reviewer_id,))
            reviewer = cursor.fetchone()

            if not reviewer:
                return jsonify({"error": "Reviewer could not be found" }), 404
            
            return jsonify(reviewer)
        
    except ConnectionError as e:        
            return jsonify({"error": str(e)}), 503 #service unavaliable
        
    except Exception as e:
        print(f"SQL Hata Detayi: {e}")
        return jsonify({
            "error": "Veritabanı sorgusu başarısız oldu! ",
            "details": str(e)
        }), 500
            
                
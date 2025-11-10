from flask import Blueprint, jsonify, current_app

#1. Blueprint oluşturlur
reviewer_bp = Blueprint('reviewers', __name__)

#2 All reviewers routes
@reviewer_bp.route('/reviewers', methods=['GET'])
def get_all_reviewers():
    """Veritabanindan tüm reviewrs kayitlariini çeker"""

    #MySQL bağlantısını init_app ile oluşturduğmuz havuzdan alırız
    db_pool = current_app.extensions.get('mysqlpool')

    if not db_pool:
        return jsonify({
            "message": "Veritabanı bağlantısı kurulamadı. Lütfen sunucunuzu kontrol edin.", 
            "data": []
        }), 503 # service unavaliable
    
    try:
        with db_pool.get_conn() as conn:
            cursor = conn.cursor(dictionary=True)

            query = "SELECT reviewer_id, gender, birthdate, education_level FROM Reviewer LIMIT 50;"
            cursor.execute(query)
            reviewers =cursor.fetchall()

            return jsonify(reviewers)
        
    except Exception as e:
        print(f"SQL Hata Detayi: {e}")
        return jsonify({
            "error": "Veritabani sorgusu basarisiz oldu(Tablo var mi kontrol edin!)", 
            "details": str(e)
        }), 500
    
#3. GET ID ile reviewers rotası
@reviewer_bp.route('/reviewers/<int:reviewer_id>', methods=['GET'])
def get_reviewer_by_id(reviewer_id):
    """Belirli bir reviewers ID'ye bakarak getirir."""

    db_pool = current_app.extensions.get('mysqlpool')

    if not db_pool:
        return jsonify({
            "message": "Veritaban bağlantısı kurulamadı.", 
            "data": []
        }), 503
    try:
        with db_pool.get_conn() as conn:
            cursor = conn.cursor(dictionary=True)

            query = """
                    SELECT reviewer_id, gender, birthdate, education_level FROM Reviewer  
                    WHERE reviewer_id = %s; 
                """
            cursor.execute(query, (reviewer_id,))
            reviewer = cursor.fetchone()

            if not reviewer:
                return jsonify({
                    "message": "Reviewer bulunamadı.",
                    "reviewer_id": reviewer_id
                }), 404
            
            return jsonify(reviewer)
        
    except Exception as e:
        print(f"SQL Hata Detayi: {e}")
        return jsonify({
            "error": "Veritabanı sorgusu başarısız oldu! ",
            "details": str(e)
        }), 500
            
                
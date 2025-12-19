from flask import Blueprint, jsonify
from flask_login import current_user

dashboard_bp = Blueprint('dashboard', __name__)

def get_db_connection():
    from flask import current_app
    db_pool = current_app.extensions.get('mysqlpool') or getattr(current_app, 'db_pool', None)
    if not db_pool:
        raise ConnectionError("Database connection failed.")
    return db_pool.get_connection()

@dashboard_bp.route('/dashboard/stats', methods=['GET'])
def get_dashboard_stats():
    try:
        with get_db_connection() as conn:
            cursor = conn.cursor(dictionary=True)
            
            # 1. TEMEL SAYAÇLAR
            stats = {}
            cursor.execute("SELECT COUNT(*) as c FROM Film")
            stats['total_films'] = cursor.fetchone()['c']
            
            cursor.execute("SELECT COUNT(*) as c FROM Actor")
            stats['total_actors'] = cursor.fetchone()['c']
            
            cursor.execute("SELECT COUNT(*) as c FROM Director")
            stats['total_directors'] = cursor.fetchone()['c']
            
            cursor.execute("SELECT COUNT(*) as c FROM User")
            stats['total_users'] = cursor.fetchone()['c']

            # 2. ÖNE ÇIKANLAR
            
            # En Yüksek Puanlı Film
            cursor.execute("SELECT title, imdb_rating, year FROM Film ORDER BY imdb_rating DESC LIMIT 1")
            stats['top_rated'] = cursor.fetchone()

            # En Çok Hasılat Yapan Film
            cursor.execute("SELECT title, gross, year FROM Film ORDER BY gross DESC LIMIT 1")
            stats['top_grossing'] = cursor.fetchone()
            
            # En Uzun Film
            cursor.execute("SELECT title, runtime, year FROM Film ORDER BY runtime DESC LIMIT 1")
            stats['longest_movie'] = cursor.fetchone()

            # Kullanıcının Favori Sayısı (Eğer giriş yapmışsa)
            if current_user.is_authenticated:
                cursor.execute("SELECT COUNT(*) as c FROM User_Favorite WHERE user_id = %s", (current_user.id,))
                stats['my_fav_count'] = cursor.fetchone()['c']
            else:
                stats['my_fav_count'] = 0

            return jsonify(stats)

    except Exception as e:
        print(f"[ERROR] Dashboard Stats: {e}")
        return jsonify({"error": str(e)}), 500
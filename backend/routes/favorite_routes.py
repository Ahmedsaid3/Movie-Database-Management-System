from flask import Blueprint, jsonify, current_app, request
from flask_login import login_required, current_user

favorite_bp = Blueprint('favorites', __name__)

def get_db_connection():
    db_pool = current_app.extensions.get('mysqlpool') or getattr(current_app, 'db_pool', None)
    if not db_pool:
        raise ConnectionError("Database connection failed.")
    return db_pool.get_connection()

# ---------------------------------------------------------
# 1. TOGGLE FAVORITE (Ekle/Çıkar)
# ---------------------------------------------------------
@favorite_bp.route('/favorites/toggle', methods=['POST'])
@login_required
def toggle_favorite():
    """
    Eğer film favorilerde yoksa ekler, varsa çıkarır.
    """
    data = request.get_json()
    film_id = data.get('film_id')
    user_id = current_user.id

    if not film_id:
        return jsonify({"error": "Film ID is required"}), 400

    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            
            # Önce var mı diye kontrol et
            check_query = "SELECT 1 FROM User_Favorite WHERE user_id = %s AND film_id = %s"
            cursor.execute(check_query, (user_id, film_id))
            exists = cursor.fetchone()

            if exists:
                # Varsa sil (Unfavorite)
                delete_query = "DELETE FROM User_Favorite WHERE user_id = %s AND film_id = %s"
                cursor.execute(delete_query, (user_id, film_id))
                action = "removed"
            else:
                # Yoksa ekle (Favorite)
                insert_query = "INSERT INTO User_Favorite (user_id, film_id) VALUES (%s, %s)"
                cursor.execute(insert_query, (user_id, film_id))
                action = "added"
            
            conn.commit()
            return jsonify({"message": "Success", "action": action, "film_id": film_id})

    except Exception as e:
        return jsonify({"error": str(e)}), 500

# ---------------------------------------------------------
# 2. GET USER FAVORITES (Kullanıcının Favorileri)
# ---------------------------------------------------------
@favorite_bp.route('/favorites', methods=['GET'])
@login_required
def get_user_favorites():
    """
    Giriş yapan kullanıcının favori filmlerini listeler.
    """
    user_id = current_user.id
    try:
        with get_db_connection() as conn:
            cursor = conn.cursor(dictionary=True)
            query = """
                SELECT f.film_id, f.title, f.year, f.imdb_rating, uf.added_at
                FROM Film f
                JOIN User_Favorite uf ON f.film_id = uf.film_id
                WHERE uf.user_id = %s
                ORDER BY uf.added_at DESC
            """
            cursor.execute(query, (user_id,))
            favorites = cursor.fetchall()
            
            # Tarih formatını düzelt
            for fav in favorites:
                if fav['added_at']:
                    fav['added_at'] = str(fav['added_at'])

            return jsonify({"data": favorites})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

# ---------------------------------------------------------
# 3. CHECK STATUS (Bir film favoride mi?)
# ---------------------------------------------------------
@favorite_bp.route('/favorites/check/<int:film_id>', methods=['GET'])
@login_required
def check_favorite_status(film_id):
    user_id = current_user.id
    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT 1 FROM User_Favorite WHERE user_id=%s AND film_id=%s", (user_id, film_id))
            exists = cursor.fetchone()
            return jsonify({"is_favorite": bool(exists)})
    except Exception as e:
        return jsonify({"error": str(e)}), 500
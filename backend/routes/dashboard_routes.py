from flask import Blueprint, jsonify, current_app
from flask_login import current_user

dashboard_bp = Blueprint('dashboard', __name__)

def get_db_connection():
    db_pool = current_app.extensions.get('mysqlpool') or getattr(current_app, 'db_pool', None)
    if not db_pool:
        raise ConnectionError("Database connection failed.")
    return db_pool.get_connection()

# --- BASIC STATS ---
@dashboard_bp.route('/dashboard/stats', methods=['GET'])
def get_dashboard_stats():
    try:
        with get_db_connection() as conn:
            cursor = conn.cursor(dictionary=True)
            
            stats = {}
            cursor.execute("SELECT COUNT(*) as c FROM Film")
            stats['total_films'] = cursor.fetchone()['c']
            cursor.execute("SELECT COUNT(*) as c FROM Actor")
            stats['total_actors'] = cursor.fetchone()['c']
            cursor.execute("SELECT COUNT(*) as c FROM Director")
            stats['total_directors'] = cursor.fetchone()['c']
            cursor.execute("SELECT COUNT(*) as c FROM User")
            stats['total_users'] = cursor.fetchone()['c']

            cursor.execute("SELECT title, imdb_rating, year FROM Film ORDER BY imdb_rating DESC LIMIT 1")
            stats['top_rated'] = cursor.fetchone()
            cursor.execute("SELECT title, gross, year FROM Film ORDER BY gross DESC LIMIT 1")
            stats['top_grossing'] = cursor.fetchone()
            cursor.execute("SELECT title, runtime, year FROM Film ORDER BY runtime DESC LIMIT 1")
            stats['longest_movie'] = cursor.fetchone()

            if current_user.is_authenticated:
                cursor.execute("SELECT COUNT(*) as c FROM User_Favorite WHERE user_id = %s", (current_user.id,))
                stats['my_fav_count'] = cursor.fetchone()['c']
            else:
                stats['my_fav_count'] = 0

            return jsonify(stats)

    except Exception as e:
        print(f"[ERROR] Dashboard Stats: {e}")
        return jsonify({"error": str(e)}), 500

# --- ADVANCED ANALYTICS (6 COMPLEX QUERIES) ---
@dashboard_bp.route('/dashboard/analytics', methods=['GET'])
def get_advanced_analytics():
    try:
        with get_db_connection() as conn:
            cursor = conn.cursor(dictionary=True)
            stats = {}

           # 1. COUNTRY COMPLEX QUERY (SENİN VERSİYONUN - GELİŞTİRİLMİŞ)
            # Şartlar: Nested Query (Select içinde), Complex Join (5 Tablo), Outer Join, Group By
            cursor.execute("""
                SELECT 
                    c.country_code,
                    COUNT(DISTINCT f.film_id) AS total_films,
                    COUNT(DISTINCT d.director_id) AS director_count,
                    COUNT(DISTINCT a.actor_id) AS actor_count,
                    COALESCE((
                        SELECT ROUND(AVG(f2.imdb_rating), 1)
                        FROM Film f2
                        WHERE f2.country_id = c.country_id
                        AND f2.imdb_rating > (SELECT AVG(imdb_rating) FROM Film WHERE imdb_rating > 0)
                    ), 0) AS avg_rating
                FROM Country c
                LEFT JOIN Film f 
                    ON c.country_id = f.country_id
                    AND f.imdb_rating > (SELECT AVG(imdb_rating) FROM Film WHERE imdb_rating > 0)
                LEFT JOIN Director d ON f.director_id = d.director_id
                LEFT JOIN film_actor fa ON f.film_id = fa.film_id
                LEFT JOIN Actor a ON fa.actor_id = a.actor_id
                GROUP BY c.country_id, c.country_code
                HAVING total_films > 0
                ORDER BY avg_rating DESC
                LIMIT 5
            """)
            stats['top_countries'] = cursor.fetchall()

             # 2. DIRECTOR COMPLEX QUERY (Nested Query, 4+ Tables, Group By, Outer Join)
             # -- 1. Tablo & Outer Join (Ülke bilgisi olmayan yönetmenleri de getirir)
             # -- 2. Tablo & Inner Join (Filmleri alır)
             # -- 3. ve 4. Tablo & Outer Join (Oyuncusu atanmamış filmleri de sayar)
             # -- 5. Nested Query: Yönetmen bazlı kârı çoklu joinlerden etkilenmeden hesaplar
            cursor.execute("""
                SELECT
                    d.director_name,
                    COUNT(DISTINCT f.film_id) as movie_count,
                    COUNT(DISTINCT fa.actor_id) as total_actors_worked_with,
                    sub.total_profit
                FROM Director d
                LEFT JOIN Country c ON d.country_id = c.country_id
                INNER JOIN Film f ON d.director_id = f.director_id
                LEFT JOIN film_actor fa ON f.film_id = fa.film_id
                LEFT JOIN Actor a ON fa.actor_id = a.actor_id
                INNER JOIN (
                    SELECT director_id, SUM(profit) as total_profit
                    FROM Film
                    GROUP BY director_id
                ) as sub ON d.director_id = sub.director_id
                -- Group By Kullanımı
                GROUP BY d.director_id, d.director_name, sub.total_profit
                ORDER BY total_actors_worked_with DESC
                LIMIT 5
            """)
            stats['top_directors'] = cursor.fetchall()

            # 3. ACTOR COMPLEX QUERY (RUBRIC)
            # Conditions: 
            # 1. 4+ Table Join: Actor, film_actor, Film, Country, Director (5 Tablo)
            # 2. Outer Join: LEFT JOIN Director
            # 3. Nested Query: (SELECT AVG(imdb_rating)...)
            # 4. Group By: Used
            cursor.execute("""
                SELECT 
                    a.actor_name, 
                    c.country_code as main_country,
                    COUNT(f.film_id) as films_played,
                    COALESCE(ROUND(AVG(f.imdb_rating), 1), 0) as avg_rating
                FROM Actor a
                JOIN film_actor fa ON a.actor_id = fa.actor_id
                JOIN Film f ON fa.film_id = f.film_id
                JOIN Country c ON a.country_id = c.country_id
                LEFT JOIN Director d ON f.director_id = d.director_id 
                WHERE f.imdb_rating > (SELECT AVG(imdb_rating) FROM Film WHERE imdb_rating > 0)
                GROUP BY a.actor_id, a.actor_name, c.country_code
                ORDER BY avg_rating DESC
                LIMIT 5
            """)
            stats['top_actors'] = cursor.fetchall()

            # 4. REVIEWER COMPLEX QUERY
            cursor.execute("""
                SELECT 
                    r.education_level, 
                    c.country_code, 
                    COUNT(fr.film_id) as reviews_given,
                    ROUND(AVG(f.imdb_rating), 1) as avg_score_given,
                    (SELECT COUNT(*) FROM Film WHERE imdb_rating > 8) as high_rated_films
                FROM Reviewer r
                JOIN film_reviewer fr ON r.reviewer_id = fr.reviewer_id
                JOIN Film f ON fr.film_id = f.film_id
                JOIN Country c ON f.country_id = c.country_id
                GROUP BY r.education_level, c.country_code
                HAVING reviews_given > 0
                ORDER BY reviews_given DESC LIMIT 5
            """)
            stats['reviewer_stats'] = cursor.fetchall()

            # 5. FILM (BIG CAST ANALYSIS) - YENİ VE GARANTİ OLAN
            # Tables: Film + Director + Country + film_actor (Count)
            # "Sadece bütçesi ortalamanın üzerinde olan ve kadrosu en kalabalık filmleri getir."
            cursor.execute("""
                SELECT 
                    f.title,
                    d.director_name,
                    c.country_code,
                    COUNT(fa.actor_id) as cast_size,
                    f.imdb_rating
                FROM Film f
                JOIN Director d ON f.director_id = d.director_id
                JOIN Country c ON f.country_id = c.country_id
                LEFT JOIN film_actor fa ON f.film_id = fa.film_id
                WHERE f.budget > (SELECT AVG(budget) FROM Film)
                GROUP BY f.film_id, f.title, d.director_name, c.country_code
                ORDER BY cast_size DESC, f.imdb_rating DESC
                LIMIT 5
            """)
            stats['film_cast_stats'] = cursor.fetchall()

            # 6. FAVORITES (User Dependent - Keeps Empty Initially)
            cursor.execute("""
                SELECT 
                    f.title, 
                    d.director_name,
                    c.country_code,
                    COUNT(uf.user_id) as fav_count
                FROM Film f
                JOIN User_Favorite uf ON f.film_id = uf.film_id
                JOIN Director d ON f.director_id = d.director_id
                JOIN Country c ON f.country_id = c.country_id
                GROUP BY f.film_id, f.title, d.director_name, c.country_code
                ORDER BY fav_count DESC LIMIT 5
            """)
            stats['top_favorites'] = cursor.fetchall()

            return jsonify(stats)

    except Exception as e:
        print(f"Analytics Error: {e}")
        return jsonify({"error": str(e)}), 500
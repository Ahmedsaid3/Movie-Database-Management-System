from flask import Blueprint, jsonify, current_app, request
import datetime

actor_bp = Blueprint('actors', __name__)

def get_db_connection():
    """Retrieves a database connection from the application pool."""
    db_pool = getattr(current_app, 'db_pool', None)
    if not db_pool:
        raise ConnectionError("Database connection pool is not initialized.")
    return db_pool.get_connection()

@actor_bp.route('/actors', methods=['GET'])
def get_all_actors():
    """
    Retrieves a paginated list of actors with support for filtering, sorting, and age calculation.
    Query Params:
        - page (int): Page number (default: 1)
        - size (int): Items per page (default: 10)
        - sort (str): Column to sort by (default: actor_id)
        - order (str): ASC or DESC
        - name (str): Search term for actor name
        - min_age, max_age (int): Age range filters
    """
    try:
        conn = get_db_connection()
        if not conn:
            return jsonify({"message": "Database connection unavailable.", "data": []}), 503

        # Extract query parameters
        page = int(request.args.get('page', 1)) 
        size = int(request.args.get('size', 10)) 
        sort_by = request.args.get('sort', 'actor_id') 
        order = request.args.get('order', 'ASC')       
        
        name_filter = request.args.get('name', '')     
        min_age = request.args.get('min_age')
        max_age = request.args.get('max_age')
        
        offset = (page - 1) * size

        # Validate sort parameters to prevent SQL injection
        allowed_sorts = ['actor_id', 'actor_name', 'actor_facebook_like', 'actor_birthdate']
        if sort_by not in allowed_sorts:
            sort_by = 'actor_id'
        if order.upper() not in ['ASC', 'DESC']:
            order = 'ASC'

        with conn:
            cursor = conn.cursor(dictionary=True)

            # Base query including dynamic age calculation
            base_query = f"""
                SELECT 
                    a.actor_id,
                    a.actor_name,
                    a.actor_birthdate,
                    a.actor_facebook_like,
                    c.country_code,
                    c.continent,
                    TIMESTAMPDIFF(YEAR, a.actor_birthdate, CURDATE()) as age
                FROM Actor a
                LEFT JOIN Country c ON a.country_id = c.country_id
            """

            where_clauses = []
            params = []
            
            # Apply filters
            if name_filter:
                where_clauses.append("a.actor_name LIKE %s")
                params.append(f"%{name_filter}%")
            
            if min_age and min_age.isdigit():
                where_clauses.append("TIMESTAMPDIFF(YEAR, a.actor_birthdate, CURDATE()) >= %s")
                params.append(int(min_age))
                
            if max_age and max_age.isdigit():
                where_clauses.append("TIMESTAMPDIFF(YEAR, a.actor_birthdate, CURDATE()) <= %s")
                params.append(int(max_age))

            if where_clauses:
                base_query += " WHERE " + " AND ".join(where_clauses)
            
            # Get total count for pagination metadata
            count_query = "SELECT COUNT(*) FROM Actor a"
            if where_clauses:
                 count_query += " WHERE " + " AND ".join(where_clauses)
                 
            cursor.execute(count_query, params)
            total_actors = cursor.fetchone()['COUNT(*)']

            # Execute final query with pagination
            final_query = f"{base_query} ORDER BY {sort_by} {order} LIMIT %s OFFSET %s"
            params.extend([size, offset])
            
            cursor.execute(final_query, params)
            actors = cursor.fetchall()

            return jsonify({
                "total": total_actors,
                "page": page,
                "size": size,
                "data": actors
            })

    except Exception as e:
        # Log the error internally in a real scenario
        print(f"[ERROR] get_all_actors: {e}")
        return jsonify({"error": "Internal Server Error"}), 500

@actor_bp.route('/actors/<int:actor_id>', methods=['GET'])
def get_actor_details(actor_id):
    """Retrieves details and filmography for a specific actor."""
    try:
        conn = get_db_connection()
        if not conn:
            return jsonify({"message": "Database connection unavailable."}), 503

        with conn:
            cursor = conn.cursor(dictionary=True)

            # Fetch actor metadata
            query = """
                SELECT 
                    a.actor_id,
                    a.actor_name,
                    a.actor_birthdate,
                    a.actor_facebook_like,
                    c.country_code,
                    c.continent,
                    c.country_id
                FROM Actor a
                LEFT JOIN Country c ON a.country_id = c.country_id
                WHERE a.actor_id = %s;
            """
            cursor.execute(query, (actor_id,))
            actor = cursor.fetchone()

            if not actor:
                return jsonify({"message": "Actor not found."}), 404

            # Fetch related films
            film_query = """
                SELECT f.film_id, f.title, f.year, f.imdb_rating
                FROM Film f
                JOIN film_actor fa ON f.film_id = fa.film_id
                WHERE fa.actor_id = %s
                ORDER BY f.year DESC;
            """
            cursor.execute(film_query, (actor_id,))
            films = cursor.fetchall()
            
            actor["films"] = films
            return jsonify(actor)

    except Exception as e:
        print(f"[ERROR] get_actor_details: {e}")
        return jsonify({"error": "Internal Server Error"}), 500

@actor_bp.route('/actors/<int:actor_id>', methods=['PUT'])
def update_actor(actor_id):
    """Updates basic information for an actor."""
    data = request.get_json()
    
    actor_name = data.get('actor_name')
    facebook_like = data.get('actor_facebook_like')
    birthdate = data.get('actor_birthdate')
    
    if not all([actor_name, facebook_like]):
        return jsonify({"error": "Name and Facebook Likes are required."}), 400

    try:
        # Data sanitization
        facebook_like = int(facebook_like)
        if not birthdate or birthdate == 'null' or birthdate == '':
            birthdate = None

        with get_db_connection() as conn:
            cursor = conn.cursor()
            update_query = """
                UPDATE Actor 
                SET actor_name = %s, 
                    actor_facebook_like = %s, 
                    actor_birthdate = %s
                WHERE actor_id = %s
            """
            cursor.execute(update_query, (actor_name, facebook_like, birthdate, actor_id))
            conn.commit()

            return jsonify({"message": "Actor updated successfully.", "id": actor_id})

    except Exception as e:
        print(f"[ERROR] update_actor: {e}")
        return jsonify({"error": "Update failed.", "details": str(e)}), 500
    
    # --- 6. COMPLEX QUERY (ANALYSIS) ---
@actor_bp.route('/actors/stats', methods=['GET'])
def get_actor_stats():
    """
    Rubric Gereksinimi: Complex SQL Query (Join 4 tables + Group By + Having)
    Amaç: En az 2 filmde oynamış aktörlerin başarı analizini (Ortalama IMDb) ve ülke bilgisini getirir.
    """
    try:
        conn = get_db_connection()
        if not conn:
            return jsonify({"error": "Database connection failed"}), 503

        with conn:
            cursor = conn.cursor(dictionary=True)
            
            # 4 Tabloyu birleştiren karmaşık analiz sorgusu
            complex_query = """
                SELECT 
                    a.actor_name,
                    c.country_code,
                    COUNT(f.film_id) as movie_count,
                    ROUND(AVG(f.imdb_rating), 1) as avg_rating,
                    MAX(f.year) as last_active_year
                FROM Actor a
                JOIN film_actor fa ON a.actor_id = fa.actor_id
                JOIN Film f ON fa.film_id = f.film_id
                JOIN Country c ON a.country_id = c.country_id
                GROUP BY a.actor_id, a.actor_name, c.country_code
                HAVING movie_count > 1
                ORDER BY avg_rating DESC
                LIMIT 10;
            """
            
            cursor.execute(complex_query)
            stats = cursor.fetchall()
            
            return jsonify(stats)

    except Exception as e:
        print(f"[ERROR] get_actor_stats: {e}")
        return jsonify({"error": str(e)}), 500
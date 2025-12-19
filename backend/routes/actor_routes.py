from flask import Blueprint, jsonify, current_app, request
from flask_login import login_required
import datetime

actor_bp = Blueprint('actors', __name__)

def get_db_connection():
    """Retrieves a database connection from the application pool."""
    db_pool = current_app.extensions.get('mysqlpool') or getattr(current_app, 'db_pool', None)
    if not db_pool:
        raise ConnectionError("Database connection failed.")
    return db_pool.get_connection()

# ---------------------------------------------------------
# 1. GET — List All Actors (WITH FILTERS & PAGINATION)
# ---------------------------------------------------------
@actor_bp.route('/actors', methods=['GET'])
def get_all_actors():
    """
    Retrieves a paginated list of actors with support for filtering, sorting, and age calculation.
    Query Params: name, min_age, max_age, sort, order, page, size
    """
    try:
        conn = get_db_connection()
        if not conn: return jsonify({"message": "Database connection unavailable.", "data": []}), 503

        # Extract query parameters
        page = int(request.args.get('page', 1)) 
        size = int(request.args.get('size', 10)) 
        sort_by = request.args.get('sort', 'actor_id') 
        order = request.args.get('order', 'ASC')       
        
        name_filter = request.args.get('name', '')     
        min_age = request.args.get('min_age')
        max_age = request.args.get('max_age')
        
        offset = (page - 1) * size

        # Validate sort parameters
        allowed_sorts = ['actor_id', 'actor_name', 'actor_facebook_like', 'actor_birthdate']
        if sort_by not in allowed_sorts: sort_by = 'actor_id'
        if order.upper() not in ['ASC', 'DESC']: order = 'ASC'

        with conn:
            cursor = conn.cursor(dictionary=True)

            # Base query including dynamic age calculation and Country Join
            base_query = f"""
                SELECT 
                    a.actor_id,
                    a.actor_name,
                    a.actor_birthdate,
                    a.actor_facebook_like,
                    c.country_code,
                    c.country_id,
                    TIMESTAMPDIFF(YEAR, a.actor_birthdate, CURDATE()) as age,
                    (SELECT COUNT(*) FROM film_actor fa WHERE fa.actor_id = a.actor_id) as movie_count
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
            
            # Get total count for pagination
            count_query = "SELECT COUNT(*) as total FROM Actor a"
            if where_clauses:
                 count_query += " WHERE " + " AND ".join(where_clauses)
                 
            cursor.execute(count_query, params)
            total_actors = cursor.fetchone()['total']

            # Execute final query with sorting and pagination
            final_query = f"{base_query} ORDER BY {sort_by} {order} LIMIT %s OFFSET %s"
            params.extend([size, offset])
            
            cursor.execute(final_query, params)
            actors = cursor.fetchall()

            # Date formatting
            for act in actors:
                if act['actor_birthdate']:
                    act['actor_birthdate'] = str(act['actor_birthdate'])

            return jsonify({
                "total": total_actors,
                "page": page,
                "size": size,
                "data": actors
            })

    except Exception as e:
        print(f"[ERROR] get_all_actors: {e}")
        return jsonify({"error": str(e)}), 500

# ---------------------------------------------------------
# 2. GET — Actor Details (PUBLIC)
# ---------------------------------------------------------
@actor_bp.route('/actors/<int:actor_id>', methods=['GET'])
def get_actor_details(actor_id):
    """Retrieves details and filmography for a specific actor."""
    try:
        with get_db_connection() as conn:
            cursor = conn.cursor(dictionary=True)

            # Fetch actor metadata
            query = """
                SELECT a.*, c.country_code, c.continent
                FROM Actor a
                LEFT JOIN Country c ON a.country_id = c.country_id
                WHERE a.actor_id = %s;
            """
            cursor.execute(query, (actor_id,))
            actor = cursor.fetchone()

            if not actor: return jsonify({"message": "Actor not found."}), 404
            
            if actor['actor_birthdate']:
                actor['actor_birthdate'] = str(actor['actor_birthdate'])

            # Fetch related films
            film_query = """
                SELECT f.title, f.year, f.imdb_rating
                FROM Film f
                JOIN film_actor fa ON f.film_id = fa.film_id
                WHERE fa.actor_id = %s
                ORDER BY f.year DESC
                LIMIT 20;
            """
            cursor.execute(film_query, (actor_id,))
            actor["films"] = cursor.fetchall()
            
            return jsonify(actor)

    except Exception as e:
        return jsonify({"error": str(e)}), 500

# ---------------------------------------------------------
# 3. CREATE — Add Actor (LOGIN REQUIRED)
# ---------------------------------------------------------
@actor_bp.route('/actors', methods=['POST'])
@login_required
def create_actor():
    data = request.get_json()
    name = data.get('actor_name')
    country_id = data.get('country_id')

    if not name or not country_id:
        return jsonify({"error": "Name and Country are required"}), 400

    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            
            birthdate = data.get('actor_birthdate')
            if not birthdate: birthdate = None

            query = """
                INSERT INTO Actor (actor_name, country_id, actor_birthdate, actor_facebook_like)
                VALUES (%s, %s, %s, %s)
            """
            cursor.execute(query, (
                name,
                country_id,
                birthdate,
                data.get('actor_facebook_like', 0)
            ))
            conn.commit()
            return jsonify({"message": "Actor created successfully", "id": cursor.lastrowid}), 201
    except Exception as e:
        return jsonify({"error": str(e)}), 500

# ---------------------------------------------------------
# 4. UPDATE — Update Actor (LOGIN REQUIRED)
# ---------------------------------------------------------
@actor_bp.route('/actors/<int:actor_id>', methods=['PUT'])
@login_required
def update_actor(actor_id):
    data = request.get_json()
    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            
            birthdate = data.get('actor_birthdate')
            if not birthdate: birthdate = None

            query = """
                UPDATE Actor 
                SET actor_name=%s, country_id=%s, actor_birthdate=%s, actor_facebook_like=%s
                WHERE actor_id=%s
            """
            cursor.execute(query, (
                data.get('actor_name'),
                data.get('country_id'),
                birthdate,
                data.get('actor_facebook_like', 0),
                actor_id
            ))
            conn.commit()
            return jsonify({"message": "Actor updated successfully"})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

# ---------------------------------------------------------
# 5. DELETE — Delete Actor (LOGIN REQUIRED)
# ---------------------------------------------------------
@actor_bp.route('/actors/<int:actor_id>', methods=['DELETE'])
@login_required
def delete_actor(actor_id):
    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            
            # Step 1: Remove from movies first (film_actor table)
            cursor.execute("DELETE FROM film_actor WHERE actor_id = %s", (actor_id,))
            
            # Step 2: Delete Actor
            cursor.execute("DELETE FROM Actor WHERE actor_id = %s", (actor_id,))
            conn.commit()
            
            if cursor.rowcount == 0:
                return jsonify({"error": "Actor not found"}), 404
                
            return jsonify({"message": "Actor deleted successfully"})
    except Exception as e:
        return jsonify({"error": str(e)}), 500
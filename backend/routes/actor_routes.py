from flask import Blueprint, jsonify, current_app, request

# Blueprint definition for actor routes
actor_bp = Blueprint('actors', __name__)

def get_db_connection():
    """
    Retrieves a database connection from the global application pool.
    """
    # Retrieve the pool attached to the app instance in app.py
    db_pool = getattr(current_app, 'db_pool', None)

    if not db_pool:
        return None
    
    return db_pool.get_connection()

@actor_bp.route('/actors', methods=['GET'])
def get_all_actors():
    """
    Retrieves all actors with pagination and optional name filtering.
    Returns: JSON object containing pagination metadata and data list.
    """
    try:
        conn = get_db_connection()
        if not conn:
            return jsonify({
                "message": "Database connection failed.",
                "data": []
            }), 503

        # Pagination parameters (Default: Page 1, Size 10)
        page = int(request.args.get('page', 1)) 
        size = int(request.args.get('size', 10)) 
        offset = (page - 1) * size

        # Optional filter: Search by actor name
        name_filter = request.args.get('name', None)

        with conn:
            cursor = conn.cursor(dictionary=True)

            # Base Query: Join Actor with Country to get readable country data
            base_query = """
                SELECT 
                    a.actor_id,
                    a.actor_name,
                    a.actor_birthdate,
                    a.actor_facebook_like,
                    c.country_code,
                    c.continent
                FROM Actor a
                LEFT JOIN Country c ON a.country_id = c.country_id
            """

            # Apply filtering if a name is provided
            if name_filter:
                query = base_query + " WHERE a.actor_name LIKE %s ORDER BY a.actor_name LIMIT %s OFFSET %s;"
                params = (f"%{name_filter}%", size, offset)
                
                # Count total records matching the filter for pagination
                count_query = "SELECT COUNT(*) AS total FROM Actor a WHERE a.actor_name LIKE %s;"
                count_params = (f"%{name_filter}%",)
            else:
                query = base_query + " ORDER BY a.actor_name LIMIT %s OFFSET %s;"
                params = (size, offset)
                
                # Count total records in the table
                count_query = "SELECT COUNT(*) AS total FROM Actor;"
                count_params = ()

            # Execute main data query
            cursor.execute(query, params)
            actors = cursor.fetchall()

            # Execute count query
            cursor.execute(count_query, count_params)
            total_result = cursor.fetchone()
            total = total_result['total'] if total_result else 0

            # Standardized API Response
            return jsonify({
                "page": page,
                "size": size,
                "total": total,
                "data": actors
            })

    except Exception as e:
        # Log the actual error to the console for debugging
        print(f"SQL Error: {e}")
        return jsonify({
            "error": "Database query failed.",
            "details": str(e)
        }), 500

@actor_bp.route('/actors/<int:actor_id>', methods=['GET'])
def get_actor_by_id(actor_id):
    """
    Retrieves a single actor by ID, including country details and related films.
    """
    try:
        conn = get_db_connection()
        if not conn:
            return jsonify({"message": "Database connection failed."}), 503

        with conn:
            cursor = conn.cursor(dictionary=True)

            # Query actor details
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

            # Fetch related films for this actor
            film_query = """
                SELECT f.film_id, f.title, f.year, f.imdb_rating
                FROM Film f
                JOIN film_actor fa ON f.film_id = fa.film_id
                WHERE fa.actor_id = %s;
            """
            cursor.execute(film_query, (actor_id,))
            films = cursor.fetchall()
            
            # Attach films to the actor object
            actor["films"] = films

            return jsonify(actor)

    except Exception as e:
        return jsonify({"error": str(e)}), 500
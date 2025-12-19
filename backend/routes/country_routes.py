from flask import Blueprint, jsonify, current_app, request
from flask_login import login_required # Required for protection

country_bp = Blueprint('countries', __name__)

def get_db_connection():
    """Retrieves a database connection from the application pool."""
    db_pool = current_app.extensions.get('mysqlpool') or getattr(current_app, 'db_pool', None)
    if not db_pool:
        raise ConnectionError("Database connection failed.")
    return db_pool.get_connection()

# ---------------------------------------------------------
# 1. GET — List All Countries (PUBLIC)
# ---------------------------------------------------------
@country_bp.route('/countries', methods=['GET'])
def get_all_countries():
    """Retrieves a paginated list of countries."""
    try:
        conn = get_db_connection()
        if not conn: return jsonify({"message": "Database connection failed."}), 503

        page = int(request.args.get('page', 1))
        size = int(request.args.get('size', 20))
        offset = (page - 1) * size

        base_query = """
            SELECT country_id, country_code, population, continent, development_level, location_link
            FROM Country
        """
        # (Filtering logic can be added here)
        final_query = base_query + " LIMIT %s OFFSET %s"
        
        with conn:
            cursor = conn.cursor(dictionary=True)
            # Get total count for pagination
            cursor.execute("SELECT COUNT(*) as total FROM Country")
            total = cursor.fetchone()['total']

            cursor.execute(final_query, (size, offset))
            countries = cursor.fetchall()
            
            return jsonify({"data": countries, "total": total, "page": page})

    except Exception as e:
        print(f"[ERROR] get_all_countries: {e}")
        return jsonify({"error": str(e)}), 500

# ---------------------------------------------------------
# 2. GET — Country Details (PUBLIC)
# ---------------------------------------------------------
@country_bp.route('/countries/<int:country_id>', methods=['GET'])
def get_country_details(country_id):
    """Retrieves details of a specific country including its movies."""
    try:
        with get_db_connection() as conn:
            cursor = conn.cursor(dictionary=True)
            
            # Fetch Country Info
            cursor.execute("SELECT * FROM Country WHERE country_id = %s", (country_id,))
            country = cursor.fetchone()
            if not country: return jsonify({"error": "Country not found"}), 404

            # Fetch Associated Movies (via Country_Film table)
            film_query = """
                SELECT f.title, f.year, f.imdb_rating 
                FROM Film f 
                JOIN Country_Film cf ON f.film_id = cf.film_id 
                WHERE cf.country_id = %s
            """
            cursor.execute(film_query, (country_id,))
            country['films'] = cursor.fetchall()

            return jsonify(country)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

# ---------------------------------------------------------
# 3. CREATE — Add New Country (LOGIN REQUIRED)
# ---------------------------------------------------------
@country_bp.route('/countries', methods=['POST'])
@login_required  # <--- SECURITY GUARD
def create_country():
    """Creates a new country record."""
    data = request.get_json()
    country_code = data.get('country_code')
    
    if not country_code:
        return jsonify({"error": "Country Code (Name) is required"}), 400

    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            query = """
                INSERT INTO Country (country_code, population, continent, development_level, location_link)
                VALUES (%s, %s, %s, %s, %s)
            """
            cursor.execute(query, (
                country_code, 
                data.get('population'), 
                data.get('continent'), 
                data.get('development_level'), 
                data.get('location_link')
            ))
            conn.commit()
            return jsonify({"message": "Country created successfully", "id": cursor.lastrowid}), 201
    except Exception as e:
        return jsonify({"error": str(e)}), 500

# ---------------------------------------------------------
# 4. UPDATE — Update Country (LOGIN REQUIRED)
# ---------------------------------------------------------
@country_bp.route('/countries/<int:country_id>', methods=['PUT'])
@login_required  # <--- SECURITY GUARD
def update_country(country_id):
    """Updates an existing country record."""
    data = request.get_json()
    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            query = """
                UPDATE Country 
                SET country_code=%s, population=%s, continent=%s, development_level=%s, location_link=%s
                WHERE country_id=%s
            """
            cursor.execute(query, (
                data.get('country_code'),
                data.get('population'),
                data.get('continent'),
                data.get('development_level'),
                data.get('location_link'),
                country_id
            ))
            conn.commit()
            return jsonify({"message": "Country updated successfully"})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

# ---------------------------------------------------------
# 5. DELETE — Delete Country (LOGIN REQUIRED)
# ---------------------------------------------------------
@country_bp.route('/countries/<int:country_id>', methods=['DELETE'])
@login_required  # <--- SECURITY GUARD
def delete_country(country_id):
    """Deletes a country record."""
    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            
            # Check for Foreign Key Constraints
            # If country has associated films or directors, prevent deletion.
            try:
                cursor.execute("DELETE FROM Country WHERE country_id = %s", (country_id,))
                conn.commit()
            except Exception as sql_err:
                if "foreign key constraint fails" in str(sql_err).lower():
                    return jsonify({"error": "Cannot delete: This country has associated directors or films."}), 400
                raise sql_err

            if cursor.rowcount == 0:
                return jsonify({"error": "Country not found"}), 404
            
            return jsonify({"message": "Country deleted successfully"})
    except Exception as e:
        return jsonify({"error": str(e)}), 500
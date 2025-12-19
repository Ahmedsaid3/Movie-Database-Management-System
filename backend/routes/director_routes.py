from flask import Blueprint, jsonify, current_app, request
from flask_login import login_required

director_bp = Blueprint('directors', __name__)

def get_db_connection():
    db_pool = current_app.extensions.get('mysqlpool') or getattr(current_app, 'db_pool', None)
    if not db_pool:
        raise ConnectionError("Database connection failed.")
    return db_pool.get_connection()

def normalize_member_status(status):
    if status is None: return 'No'
    s = str(status).strip().lower()
    if s in ['yes', '1', 'true', 'evet', 'y']: return 'Yes'
    return 'No'

# ---------------------------------------------------------
# 1. GET — List All Directors (ADVANCED FILTERS)
# ---------------------------------------------------------
@director_bp.route('/directors', methods=['GET'])
def get_all_directors():
    """
    Retrieves directors with Name, Country, DCA Member, Age filters and Sorting.
    """
    try:
        # 1. Query Parameters
        page = int(request.args.get('page', 1))
        size = int(request.args.get('size', 10))
        offset = (page - 1) * size

        name = request.args.get('name', '')
        country_id = request.args.get('country_id')
        is_member = request.args.get('is_member') # '1' for Yes, '0' for No, or None/Empty
        min_age = request.args.get('min_age')
        max_age = request.args.get('max_age')
        
        sort_by = request.args.get('sort', 'director_id')
        order = request.args.get('order', 'DESC')

        # 2. Build SQL Query
        # We calculate 'age' and 'movie_count' on the fly
        base_query = """
            SELECT 
                d.director_id, 
                d.director_name, 
                d.director_birthdate, 
                d.member_of_dca,
                d.country_id,
                IFNULL(c.country_code, 'Unknown') as country_name,
                TIMESTAMPDIFF(YEAR, d.director_birthdate, CURDATE()) as age,
                (SELECT COUNT(*) FROM Film f WHERE f.director_id = d.director_id) as movie_count
            FROM Director d
            LEFT JOIN Country c ON d.country_id = c.country_id
        """

        where_clauses = []
        params = []

        # 3. Apply Filters
        if name:
            where_clauses.append("d.director_name LIKE %s")
            params.append(f"%{name}%")
        
        if country_id and country_id.isdigit():
            where_clauses.append("d.country_id = %s")
            params.append(int(country_id))

        if is_member in ['1', '0']:
            where_clauses.append("d.member_of_dca = %s")
            params.append(int(is_member))

        if min_age and min_age.isdigit():
            where_clauses.append("TIMESTAMPDIFF(YEAR, d.director_birthdate, CURDATE()) >= %s")
            params.append(int(min_age))

        if max_age and max_age.isdigit():
            where_clauses.append("TIMESTAMPDIFF(YEAR, d.director_birthdate, CURDATE()) <= %s")
            params.append(int(max_age))

        if where_clauses:
            base_query += " WHERE " + " AND ".join(where_clauses)

        # 4. Sorting Validation
        valid_sorts = ['director_id', 'director_name', 'age', 'movie_count']
        if sort_by not in valid_sorts: sort_by = 'director_id'
        if order.upper() not in ['ASC', 'DESC']: order = 'DESC'

        # 5. Finalize Query
        final_query = f"{base_query} ORDER BY {sort_by} {order} LIMIT %s OFFSET %s"
        params.extend([size, offset])

        with get_db_connection() as conn:
            cursor = conn.cursor(dictionary=True)
            
            # Execute Main Query
            cursor.execute(final_query, params)
            directors = cursor.fetchall()

            # Process Data
            for d in directors:
                if d['director_birthdate']:
                    d['director_birthdate'] = str(d['director_birthdate'])
                d['member_of_dca'] = normalize_member_status(d['member_of_dca'])

            # 6. Total Count (for Pagination)
            # Need to rebuild WHERE clause params for count query (exclude limit/offset)
            count_query = "SELECT COUNT(*) as total FROM Director d"
            count_params = params[:-2] # Remove size & offset
            
            if where_clauses:
                count_query += " WHERE " + " AND ".join(where_clauses)
            
            cursor.execute(count_query, count_params)
            total = cursor.fetchone()['total']

            return jsonify({"page": page, "size": size, "total": total, "data": directors})

    except Exception as e:
        print(f"[ERROR] get_all_directors: {e}")
        return jsonify({"error": str(e)}), 500

# ---------------------------------------------------------
# 2. GET — Director Details (PUBLIC)
# ---------------------------------------------------------
@director_bp.route('/directors/<int:director_id>', methods=['GET'])
def get_director_details(director_id):
    try:
        with get_db_connection() as conn:
            cursor = conn.cursor(dictionary=True)
            
            query = """
                SELECT d.*, c.country_code 
                FROM Director d 
                LEFT JOIN Country c ON d.country_id = c.country_id 
                WHERE d.director_id = %s
            """
            cursor.execute(query, (director_id,))
            director = cursor.fetchone()
            
            if not director: return jsonify({"error": "Director not found"}), 404

            director['member_of_dca'] = normalize_member_status(director['member_of_dca'])
            if director['director_birthdate']:
                director['director_birthdate'] = str(director['director_birthdate'])

            film_query = """
                SELECT film_id, title, year, imdb_rating 
                FROM Film 
                WHERE director_id = %s 
                ORDER BY year DESC
            """
            cursor.execute(film_query, (director_id,))
            director['films'] = cursor.fetchall()
                
            return jsonify(director)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

# ---------------------------------------------------------
# 3. CREATE — Add Director (LOGIN REQUIRED)
# ---------------------------------------------------------
@director_bp.route('/directors', methods=['POST'])
@login_required
def create_director():
    data = request.get_json()
    name = data.get('director_name')
    country_id = data.get('country_id')

    if not name or not country_id:
        return jsonify({"error": "Name and Country are required."}), 400

    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            
            birthdate = data.get('director_birthdate')
            if not birthdate: birthdate = None 

            query = """
                INSERT INTO Director (director_name, country_id, director_birthdate, member_of_dca)
                VALUES (%s, %s, %s, %s)
            """
            is_member = 1 if data.get('member_of_dca') == 'Yes' else 0
            
            cursor.execute(query, (name, country_id, birthdate, is_member))
            conn.commit()
            return jsonify({"message": "Director created successfully", "id": cursor.lastrowid}), 201
    except Exception as e:
        return jsonify({"error": str(e)}), 500

# ---------------------------------------------------------
# 4. UPDATE — Update Director (LOGIN REQUIRED)
# ---------------------------------------------------------
@director_bp.route('/directors/<int:director_id>', methods=['PUT'])
@login_required
def update_director(director_id):
    data = request.get_json()
    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()

            birthdate = data.get('director_birthdate')
            if not birthdate: birthdate = None 

            query = """
                UPDATE Director 
                SET director_name = %s, director_birthdate = %s, country_id = %s, member_of_dca = %s
                WHERE director_id = %s
            """
            is_member = 1 if data.get('member_of_dca') == 'Yes' else 0
            
            cursor.execute(query, (
                data.get('director_name'), 
                birthdate, 
                data.get('country_id'), 
                is_member, 
                director_id
            ))
            conn.commit()
            return jsonify({"message": "Director updated successfully"})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

# ---------------------------------------------------------
# 5. DELETE — Delete Director (LOGIN REQUIRED)
# ---------------------------------------------------------
@director_bp.route('/directors/<int:director_id>', methods=['DELETE'])
@login_required
def delete_director(director_id):
    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            
            cursor.execute("DELETE FROM director_film WHERE director_id = %s", (director_id,))
            
            try:
                cursor.execute("DELETE FROM Director WHERE director_id = %s", (director_id,))
                conn.commit()
            except Exception as sql_err:
                if "foreign key" in str(sql_err).lower():
                    return jsonify({
                        "error": "Cannot delete this director because they have movies in the Film archive."
                    }), 400
                raise sql_err

            if cursor.rowcount == 0: 
                return jsonify({"error": "Director not found"}), 404
            
            return jsonify({"message": "Director deleted successfully"})
            
    except Exception as e:
        return jsonify({"error": str(e)}), 500
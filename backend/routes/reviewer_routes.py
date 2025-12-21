from flask import Blueprint, jsonify, current_app, request
from flask_login import login_required

reviewer_bp = Blueprint('reviewers', __name__)

def get_db_connection():
    db_pool = current_app.extensions.get('mysqlpool') or getattr(current_app, 'db_pool', None)
    if not db_pool:
        raise ConnectionError("Database connection failed.")
    return db_pool.get_connection()

# ---------------------------------------------------------
# 1. GET — List All Reviewers
# ---------------------------------------------------------
@reviewer_bp.route('/reviewers', methods=['GET'])
def get_all_reviewers():
    try:
        page = int(request.args.get('page', 1))
        size = int(request.args.get('size', 10))
        offset = (page - 1) * size
        
        gender = request.args.get('gender')
        edu = request.args.get('education')
        rev_id = request.args.get('id')
        sort_by = request.args.get('sort', 'reviewer_id')
        
        base_query = """
            SELECT r.reviewer_id, r.gender, r.reviewer_birthdate, r.education_level, 
                   c.country_code, c.country_id
            FROM Reviewer r
            LEFT JOIN Country c ON r.country_id = c.country_id
            WHERE 1=1
        """
        params = []
        
        if gender and gender != 'All':
            base_query += " AND r.gender = %s"
            params.append(gender)
        if edu and edu != 'All':
            base_query += " AND r.education_level = %s"
            params.append(edu)
        if rev_id:
            base_query += " AND r.reviewer_id = %s"
            params.append(rev_id)
            
        allowed_sorts = ['reviewer_id', 'reviewer_birthdate']
        if sort_by not in allowed_sorts: sort_by = 'reviewer_id'
        
        base_query += f" ORDER BY r.{sort_by} ASC LIMIT %s OFFSET %s"
        params.extend([size, offset])

        with get_db_connection() as conn:
            cursor = conn.cursor(dictionary=True)
            cursor.execute(base_query, params)
            reviewers = cursor.fetchall()

            count_query = "SELECT COUNT(*) as total FROM Reviewer r WHERE 1=1"
            count_params = []
            if gender and gender != 'All': count_query += " AND r.gender = %s"; count_params.append(gender)
            if edu and edu != 'All': count_query += " AND r.education_level = %s"; count_params.append(edu)
            if rev_id: count_query += " AND r.reviewer_id = %s"; count_params.append(rev_id)
            
            cursor.execute(count_query, count_params)
            total = cursor.fetchone()['total']

            return jsonify({"data": reviewers, "total": total, "page": page})
        
    except Exception as e:
        print(f"[ERROR] get_all_reviewers: {e}")
        return jsonify({"error": str(e)}), 500

# ---------------------------------------------------------
# 2. GET — Reviewer Details (GÜNCELLENDİ: FİLMLER DAHİL)
# ---------------------------------------------------------
@reviewer_bp.route('/reviewers/<int:reviewer_id>', methods=['GET'])
def get_reviewer_by_id(reviewer_id):
    try:
        with get_db_connection() as conn:
            cursor = conn.cursor(dictionary=True)
            
            # 1. Reviewer Info
            query = """
                SELECT r.*, c.country_code 
                FROM Reviewer r 
                LEFT JOIN Country c ON r.country_id = c.country_id
                WHERE r.reviewer_id = %s
            """
            cursor.execute(query, (reviewer_id,))
            reviewer = cursor.fetchone()

            if not reviewer: return jsonify({"error": "Reviewer not found"}), 404

            # 2. Reviewed Movies (NEW)
            film_query = """
                SELECT f.title, f.year, f.imdb_rating
                FROM Film f
                JOIN film_reviewer fr ON f.film_id = fr.film_id
                WHERE fr.reviewer_id = %s
                LIMIT 10;
            """
            cursor.execute(film_query, (reviewer_id,))
            reviewer['films'] = cursor.fetchall()

            return jsonify(reviewer)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

# ---------------------------------------------------------
# 3. CREATE — Add Reviewer (LOGIN REQUIRED)
# ---------------------------------------------------------
@reviewer_bp.route('/reviewers', methods=['POST'])
@login_required
def create_reviewer():
    data = request.get_json()
    country_id = data.get('country_id')
    gender = data.get('gender')
    education = data.get('education_level')
    
    if not country_id:
        return jsonify({"error": "Country is required"}), 400
    valid_genders = ['Male', 'Female', 'Other'] 
    if gender and gender not in valid_genders:
         return jsonify({"error": f"Invalid gender. Allowed: {valid_genders}"}), 400
    valid_edus = ['High School', 'Bachelor', 'Master', 'PhD', 'None']
    if education and education not in valid_edus:
        return jsonify({"error": f"Invalid gender. Allowed: {valid_genders}"}), 400
    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            
            # Manual ID Generation
            cursor.execute("SELECT MAX(reviewer_id) FROM Reviewer")
            res = cursor.fetchone()
            max_id = res[0] if res and res[0] else 1000
            new_id = max_id + 1

            query = """
                INSERT INTO Reviewer (reviewer_id, country_id, reviewer_birthdate, gender, education_level)
                VALUES (%s, %s, %s, %s, %s)
            """
            cursor.execute(query, (
                new_id,
                country_id,
                data.get('reviewer_birthdate'),
                data.get('gender'),
                data.get('education_level')
            ))
            conn.commit()
            return jsonify({"message": "Reviewer created successfully", "id": new_id}), 201
    except Exception as e:
        print(f"[ERROR] create_reviewer: {e}")
        return jsonify({"error": str(e)}), 500

# ---------------------------------------------------------
# 4. UPDATE — Update Reviewer (LOGIN REQUIRED)
# ---------------------------------------------------------
@reviewer_bp.route('/reviewers/<int:reviewer_id>', methods=['PUT'])
@login_required
def update_reviewer(reviewer_id):
    data = request.get_json()
    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            query = """
                UPDATE Reviewer 
                SET country_id=%s, reviewer_birthdate=%s, gender=%s, education_level=%s
                WHERE reviewer_id=%s
            """
            cursor.execute(query, (
                data.get('country_id'),
                data.get('reviewer_birthdate'),
                data.get('gender'),
                data.get('education_level'),
                reviewer_id
            ))
            conn.commit()
            return jsonify({"message": "Reviewer updated successfully"})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

# ---------------------------------------------------------
# 5. DELETE — Delete Reviewer (LOGIN REQUIRED)
# ---------------------------------------------------------
@reviewer_bp.route('/reviewers/<int:reviewer_id>', methods=['DELETE'])
@login_required
def delete_reviewer(reviewer_id):
    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            
            cursor.execute("DELETE FROM film_reviewer WHERE reviewer_id = %s", (reviewer_id,))
            cursor.execute("DELETE FROM Reviewer WHERE reviewer_id = %s", (reviewer_id,))
            conn.commit()
            
            if cursor.rowcount == 0:
                return jsonify({"error": "Reviewer not found"}), 404
                
            return jsonify({"message": "Reviewer deleted successfully"})
    except Exception as e:
        return jsonify({"error": str(e)}), 500
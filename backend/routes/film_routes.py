from flask import Blueprint, jsonify, current_app, request
from flask_login import login_required 

film_bp = Blueprint('films', __name__)

def get_db_connection():
    db_pool = current_app.extensions.get('mysqlpool') or getattr(current_app, 'db_pool', None)
    if not db_pool:
        raise ConnectionError("Database connection failed.")
    return db_pool.get_connection()

# ---------------------------------------------------------
# 1. GET — List All Films
# ---------------------------------------------------------
@film_bp.route('/films', methods=['GET'])
def get_all_films():
    try:
        page = int(request.args.get('page', 1))
        size = int(request.args.get('size', 10))
        title = request.args.get('title', '')
        year = request.args.get('year', '')
        sort_by = request.args.get('sort', 'imdb_rating')
        order = request.args.get('order', 'DESC') 
        
        offset = (page - 1) * size

        base_query = """
            SELECT film_id, title, year, imdb_rating, runtime, budget, gross, profit 
            FROM Film WHERE 1=1
        """
        params = []

        if title:
            base_query += " AND title LIKE %s"
            params.append(f"%{title}%")
        if year and year.isdigit():
            base_query += " AND year = %s"
            params.append(int(year))
        
        valid_sorts = ['film_id', 'title', 'year', 'imdb_rating', 'profit']
        if sort_by not in valid_sorts: sort_by = 'imdb_rating'
        if order.upper() not in ['ASC', 'DESC']: order = 'DESC'

        final_query = f"{base_query} ORDER BY {sort_by} {order} LIMIT %s OFFSET %s"
        
        with get_db_connection() as conn:
            cursor = conn.cursor(dictionary=True)
            
            count_query = "SELECT COUNT(*) as total FROM Film WHERE 1=1"
            if title: count_query += " AND title LIKE %s"
            if year and year.isdigit(): count_query += " AND year = %s"
            
            cursor.execute(count_query, params if title or year else [])
            total = cursor.fetchone()['total']

            params.append(size)
            params.append(offset)
            cursor.execute(final_query, params)
            films = cursor.fetchall()
            
            return jsonify({"data": films, "total": total, "page": page, "size": size})

    except Exception as e:
        print(f"[ERROR] get_all_films: {e}")
        return jsonify({"error": str(e)}), 500

# ---------------------------------------------------------
# 2. GET — Film Details
# ---------------------------------------------------------
@film_bp.route('/films/<int:film_id>', methods=['GET'])
def get_film_details(film_id):
    try:
        with get_db_connection() as conn:
            cursor = conn.cursor(dictionary=True)
            
            # 1. Film Bilgileri (Yönetmen ve Ülke Dahil)
            # Film tablosundaki director_id ve country_id ile join yapıyoruz
            query = """
                SELECT f.*, d.director_name, c.country_code 
                FROM Film f
                LEFT JOIN Director d ON f.director_id = d.director_id
                LEFT JOIN Country c ON f.country_id = c.country_id
                WHERE f.film_id = %s
            """
            cursor.execute(query, (film_id,))
            film = cursor.fetchone()
            if not film: return jsonify({"error": "Film not found"}), 404

            # 2. Oyuncular
            act_query = """
                SELECT a.actor_name 
                FROM Actor a 
                JOIN film_actor fa ON a.actor_id = fa.actor_id 
                WHERE fa.film_id = %s 
                LIMIT 10
            """
            cursor.execute(act_query, (film_id,))
            actors = cursor.fetchall()
            film['actors'] = [a['actor_name'] for a in actors]

            # 3. Reviewers (Eleştirmenler) - EKLENECEK KISIM
            rev_query = """
                SELECT r.reviewer_id
                FROM Reviewer r
                JOIN Film_Reviewer fr ON r.reviewer_id = fr.reviewer_id
                WHERE fr.film_id = %s
            """
            cursor.execute(rev_query, (film_id,))
            reviewers = cursor.fetchall()
            
            # Listeyi oluştur ve filme ekle
            film['reviewers'] = [r['reviewer_id'] for r in reviewers]

            return jsonify(film)

    except Exception as e:
        print(f"[ERROR] get_film_details: {e}")
        return jsonify({"error": str(e)}), 500

# ---------------------------------------------------------
# 3. CREATE — Add New Film (DÜZELTİLDİ)
# ---------------------------------------------------------
@film_bp.route('/films', methods=['POST'])
# @login_required  <-- Login sistemini aktif ettiğinde bunu aç
def create_film():
    data = request.get_json()
    title = data.get('title')
    
    # Frontend'den gelen ID'ler
    director_id = data.get('director_id') 
    country_id = data.get('country_id')   

    if not title:
        return jsonify({"error": "Title is required"}), 400
    
    # HATA ÖNLEYİCİ: Eğer ID seçilmemişse varsayılan 1 (Genelde USA) atayalım ki veritabanı patlamasın.
    # Ama ideali frontend'den zorunlu seçtirmektir.
    if not director_id: return jsonify({"error": "Director is required"}), 400
    if not country_id: return jsonify({"error": "Country is required! Please select a country."}), 400


    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            
            # SQL INSERT GÜNCELLENDİ: director_id ve country_id eklendi
            query = """
                INSERT INTO Film (title, year, imdb_rating, runtime, budget, gross, profit, director_id, country_id)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            """
            budget = data.get('budget', 0)
            gross = data.get('gross', 0)
            profit = (int(gross or 0) - int(budget or 0))

            cursor.execute(query, (
                title,
                data.get('year'),
                data.get('imdb_rating'),
                data.get('runtime'),
                budget,
                gross,
                profit,
                director_id,  # <-- ARTIK EKLENİYOR
                country_id    # <-- ARTIK EKLENİYOR
            ))
            new_film_id = cursor.lastrowid
            
            # İlişki tablolarını da doldurmak istersen (Zorunlu değil çünkü Film tablosunda zaten var)
            # cursor.execute("INSERT IGNORE INTO director_film (film_id, director_id) VALUES (%s, %s)", (new_film_id, director_id))
            # cursor.execute("INSERT IGNORE INTO Country_Film (film_id, country_id) VALUES (%s, %s)", (new_film_id, country_id))

            conn.commit()
            return jsonify({"message": "Film created successfully", "id": new_film_id}), 201
            
    except Exception as e:
        print(f"[ERROR] create_film: {e}")
        return jsonify({"error": str(e)}), 500

# ---------------------------------------------------------
# 4. UPDATE — Update Film
# ---------------------------------------------------------
@film_bp.route('/films/<int:film_id>', methods=['PUT'])
def update_film(film_id):
    data = request.get_json()
    director_id = data.get('director_id')
    country_id = data.get('country_id')

    try:
        # 1. Validation (Boş Veri Kontrolü)
        title = data.get('title')
        year = data.get('year')
        
        if not title or title.strip() == "":
            return jsonify({"error": "Film Title cannot be empty!"}), 400
        if not year:
            return jsonify({"error": "Year cannot be empty!"}), 400
        

        with get_db_connection() as conn:
            cursor = conn.cursor()
            
            budget = data.get('budget', 0)
            gross = data.get('gross', 0)
            profit = int(gross or 0) - int(budget or 0)

            # Update sorgusuna da director_id ve country_id ekledik
            query = """
                UPDATE Film 
                SET title=%s, year=%s, imdb_rating=%s, runtime=%s, budget=%s, gross=%s, profit=%s, director_id=%s, country_id=%s
                WHERE film_id=%s
            """
            cursor.execute(query, (
                data.get('title'),
                data.get('year'),
                data.get('imdb_rating'),
                data.get('runtime'),
                budget,
                gross,
                profit,
                director_id,
                country_id,
                film_id
            ))
            conn.commit()
            return jsonify({"message": "Film updated successfully"})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

# ---------------------------------------------------------
# 5. DELETE — Delete Film
# ---------------------------------------------------------
@film_bp.route('/films/<int:film_id>', methods=['DELETE'])
# @login_required 
def delete_film(film_id):
    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            
            # Önce bağlı tabloları temizle (FK Hatası almamak için)
            cursor.execute("DELETE FROM film_actor WHERE film_id = %s", (film_id,))
            cursor.execute("DELETE FROM director_film WHERE film_id = %s", (film_id,))
            cursor.execute("DELETE FROM Country_Film WHERE film_id = %s", (film_id,))
            cursor.execute("DELETE FROM film_reviewer WHERE film_id = %s", (film_id,)) 

            # Şimdi filmi sil
            cursor.execute("DELETE FROM Film WHERE film_id = %s", (film_id,))
            conn.commit()
            
            if cursor.rowcount == 0:
                return jsonify({"error": "Film not found"}), 404
            
            return jsonify({"message": "Film deleted successfully"})
    except Exception as e:
        return jsonify({"error": str(e)}), 500
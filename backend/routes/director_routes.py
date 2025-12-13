from flask import Blueprint, jsonify, current_app, request

director_bp = Blueprint('directors', __name__)

# --- VERİTABANI BAĞLANTISI ---
def get_db_connection():
    db_pool = current_app.extensions.get('mysqlpool') or getattr(current_app, 'db_pool', None)
    if not db_pool:
        raise ConnectionError("MySQL havuzu bulunamadı.")
    return db_pool.get_connection()

# --- YARDIMCI: Üyelik Durumunu Standartlaştır ---
def normalize_member_status(status):
    """Veritabanından gelen veriyi Frontend için 'Yes' veya 'No' formatına çevirir."""
    if status is None:
        return 'No'
    # Gelen veriyi stringe çevir, küçült ve boşlukları temizle
    s = str(status).strip().lower()
    # Kabul edilen "Evet" değerleri
    if s in ['yes', '1', 'true', 'evet', 'y']:
        return 'Yes'
    return 'No'

# -----------------------------------------------------------
# 1. LİSTELEME (Tüm Yönetmenler)
# -----------------------------------------------------------
@director_bp.route('/directors', methods=['GET'])
def get_all_directors():
    try:
        page = int(request.args.get('page', 1))
        size = int(request.args.get('size', 10))
        search_name = request.args.get('name', '')
        offset = (page - 1) * size

        where_clauses = []
        params = []
        if search_name:
            where_clauses.append("d.director_name LIKE %s")
            params.append(f"%{search_name}%")

        where_sql = " WHERE " + " AND ".join(where_clauses) if where_clauses else ""

        # Director tablosunu 'd' olarak, Country tablosunu 'c' olarak kullanıyoruz
        query = f"""
            SELECT 
                d.director_id, 
                d.director_name, 
                d.director_birthdate, 
                d.member_of_dca,
                d.country_id,
                IFNULL(c.country_code, 'Unknown') as country_name,
                GROUP_CONCAT(f.title SEPARATOR ', ') as movies
            FROM Director d
            LEFT JOIN Country c ON d.country_id = c.country_id
            LEFT JOIN Film f ON d.director_id = f.director_id
            {where_sql}
            GROUP BY d.director_id, d.director_name, d.director_birthdate, d.member_of_dca, d.country_id, c.country_code
            ORDER BY d.director_id ASC
            LIMIT %s OFFSET %s;
        """
        
        with get_db_connection() as conn:
            cursor = conn.cursor(dictionary=True)
            cursor.execute(query, tuple(params + [size, offset]))
            directors = cursor.fetchall()

            # Verileri işle (Tarih ve Üyelik durumu)
            for d in directors:
                if d['director_birthdate']:
                    d['director_birthdate'] = str(d['director_birthdate'])
                d['member_of_dca'] = normalize_member_status(d['member_of_dca'])

            # Toplam Sayı
            count_query = f"SELECT COUNT(DISTINCT d.director_id) as total FROM Director d {where_sql}"
            cursor.execute(count_query, tuple(params))
            total = cursor.fetchone()['total']

            return jsonify({"page": page, "size": size, "total": total, "data": directors})

    except Exception as e:
        print(f"Listeleme Hatası: {e}")
        return jsonify({"error": str(e)}), 500

# -----------------------------------------------------------
# 2. TEK KAYIT GETİR (Edit Penceresi İçin)
# -----------------------------------------------------------
@director_bp.route('/directors/<int:director_id>', methods=['GET'])
def get_director_by_id(director_id):
    try:
        with get_db_connection() as conn:
            cursor = conn.cursor(dictionary=True)
            # Tüm sütunları çekiyoruz
            query = "SELECT * FROM Director WHERE director_id = %s"
            cursor.execute(query, (director_id,))
            director = cursor.fetchone()
            
            if not director:
                return jsonify({"error": "Bulunamadı"}), 404

            # Tarih düzeltmesi
            if director['director_birthdate']:
                director['director_birthdate'] = str(director['director_birthdate'])
            
            # Üyelik düzeltmesi (Burada da normalize ediyoruz ki Edit penceresi doğru açılsın)
            director['member_of_dca'] = normalize_member_status(director['member_of_dca'])
                
            return jsonify(director)
    except Exception as e:
        print(f"Detay Hatası: {e}")
        return jsonify({"error": str(e)}), 500

# -----------------------------------------------------------
# 3. ÜLKE LİSTESİ (Dropdown İçin)
# -----------------------------------------------------------
@director_bp.route('/countries', methods=['GET'])
def get_countries():
    try:
        with get_db_connection() as conn:
            cursor = conn.cursor(dictionary=True)
            cursor.execute("SELECT country_id, country_code FROM Country ORDER BY country_code ASC")
            return jsonify(cursor.fetchall())
    except Exception as e:
        return jsonify({"error": str(e)}), 500

# -----------------------------------------------------------
# 4. GÜNCELLEME (UPDATE)
# -----------------------------------------------------------
@director_bp.route('/directors/<int:director_id>', methods=['PUT'])
def update_director(director_id):
    try:
        data = request.json
        with get_db_connection() as conn:
            cursor = conn.cursor()
            query = """
                UPDATE Director 
                SET director_name = %s, director_birthdate = %s, country_id = %s, member_of_dca = %s
                WHERE director_id = %s
            """
            cursor.execute(query, (
                data.get('director_name'), 
                data.get('director_birthdate'), 
                data.get('country_id'), 
                data.get('member_of_dca'), 
                director_id
            ))
            conn.commit()
            return jsonify({"message": "Başarıyla güncellendi"})
    except Exception as e:
        print(f"Update Hatası: {e}")
        return jsonify({"error": str(e)}), 500

# -----------------------------------------------------------
# 5. SİLME (DELETE)
# -----------------------------------------------------------
@director_bp.route('/directors/<int:director_id>', methods=['DELETE'])
def delete_director(director_id):
    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM Director WHERE director_id = %s", (director_id,))
            conn.commit()
            if cursor.rowcount == 0: return jsonify({"error": "Kayıt yok"}), 404
            return jsonify({"message": "Silindi"})
    except Exception as e:
        # FK hatası yakalama
        if "foreign key" in str(e).lower():
            return jsonify({"error": "Bu yönetmenin filmleri var, önce onları silmelisiniz!"}), 400
        return jsonify({"error": str(e)}), 500


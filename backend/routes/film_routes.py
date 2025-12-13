from flask import Blueprint, jsonify, current_app, request

# 1. Blueprint oluşturulur
film_bp = Blueprint('films', __name__)

# 2. Yardımcı Fonksiyon: Veritabanı Bağlantısı
def get_db_connection():
    db_pool = current_app.extensions.get('mysqlpool') or getattr(current_app, 'db_pool', None)
    if not db_pool:
        raise ConnectionError("Veritabanı bağlantısı kurulamadı. Lütfen sunucunuzu kontrol edin.")
    # mysql.connector.pooling.MySQLConnectionPool kullanıyorsak doğru method get_connection()
    return db_pool.get_connection()

# 3. GET Tüm Filmler Rotası
@film_bp.route('/films', methods=['GET'])
def get_all_films():
    """Tüm filmleri filtreleyerek ve sayfalayarak çeker."""
    try:
        # 1. Parametreleri Al
        page = int(request.args.get('page', 1))
        size = int(request.args.get('size', 10))
        title = request.args.get('title', '')      # Arama kelimesi
        year = request.args.get('year', '')        # Yıl filtresi
        sort_by = request.args.get('sort', 'imdb_rating') # Sıralama
        
        offset = (page - 1) * size

        # 2. Dinamik SQL Sorgusu Oluşturma
        base_query = "SELECT film_id, title, year, imdb_rating FROM Film"
        where_clauses = []
        params = []

        # Eğer başlık girildiyse (Partial Match - LIKE)
        if title:
            where_clauses.append("title LIKE %s")
            params.append(f"%{title}%") # % işareti 'içinde geçen' araması yapar

        # Eğer yıl seçildiyse (Exact Match)
        if year:
            where_clauses.append("year = %s")
            params.append(year)

        # WHERE şartlarını birleştir
        if where_clauses:
            base_query += " WHERE " + " AND ".join(where_clauses)

        # Sıralama (Sort) Ekleme
        # Güvenlik için sadece izin verilen kolonları kontrol et
        allowed_sorts = {
            'year': 'year DESC',         # Yıla göre (Yeni -> Eski)
            'imdb_rating': 'imdb_rating DESC', # Puana göre (Yüksek -> Düşük)
            'film_id': 'film_id ASC'          # ID'ye göre (1, 2, 3... Artan)
        }
        order_sql = allowed_sorts.get(sort_by, 'film_id ASC') # Varsayılan sıralama
        base_query += f" ORDER BY {order_sql}"

        # Sayfalama Ekleme
        final_query = base_query + " LIMIT %s OFFSET %s;"
        
        # Parametre listesine limit ve offset'i de ekle
        params.extend([size, offset])

        with get_db_connection() as conn:
            cursor = conn.cursor(dictionary=True)
            cursor.execute(final_query, tuple(params))
            films = cursor.fetchall()
            
            # --- Toplam Sayıyı Bul (Sayfalama Butonları İçin Gerekli) ---
            # Aynı WHERE şartlarıyla COUNT almamız lazım
            count_query = "SELECT COUNT(*) AS total FROM Film"
            if where_clauses:
                count_query += " WHERE " + " AND ".join(where_clauses)
            
            # Count sorgusu için sadece filtre parametrelerini kullan (limit/offset hariç)
            count_params = params[:-2] 
            cursor.execute(count_query, tuple(count_params))
            total = cursor.fetchone()['total']

            return jsonify({
                "page": page,
                "size": size,
                "total": total,
                "data": films
            })

    except Exception as e:
        print(f"SQL Hata: {e}")
        return jsonify({"error": str(e)}), 500



# 4. GET Belirli Bir Film Rotası
@film_bp.route('/films/<int:film_id>', methods=['GET'])
def get_film_by_id(film_id):
    """
    Belirli bir filmi ID'ye göre çeker.
    EKSTRA: Yönetmen adı, Ülke kodu ve Oyuncuları da getirir.
    """
    try:
        with get_db_connection() as conn:
            cursor = conn.cursor(dictionary=True)

            # 1. Ana Film Bilgileri + Yönetmen + Ülke (JOIN işlemi)
            # Not: Director ve Country tablolarının isimlerini varsayarak yazdım.
            # Eğer tablolarda 'director_name' değil 'name' yazıyorsa düzeltebilirsin.
            query_film = """
                SELECT 
                    f.*, 
                    d.director_name, 
                    c.country_code 
                FROM Film f
                LEFT JOIN Director d ON f.director_id = d.director_id
                LEFT JOIN Country c ON f.country_id = c.country_id
                WHERE f.film_id = %s;
            """
            cursor.execute(query_film, (film_id,))
            film = cursor.fetchone()

            if not film:
                return jsonify({"error": "Film bulunamadı."}), 404

            # 2. Bu filme ait Oyuncuları (Actors) Çekme
            # Film_Actor ara tablosunu kullanarak Actor tablosuna gidiyoruz.
            query_actors = """
                SELECT a.actor_name 
                FROM Actor a
                JOIN Film_Actor fa ON a.actor_id = fa.actor_id
                WHERE fa.film_id = %s;
            """
            cursor.execute(query_actors, (film_id,))
            actors = cursor.fetchall()
            
            # Aktörleri listeye çevir (Sadece isimleri)
            actor_list = [a['actor_name'] for a in actors]
            film['actors'] = actor_list

        
            # 3. Bu filme ait Yorumları (Reviewers) Çekme
            # Film_Reviewer tablosu üzerinden Reviewer tablosuna gidiyoruz
            # (Eğer yorum içeriği Film_Reviewer tablosundaysa 'fr.content' gibi çekmelisin)
            query_reviews = """
                SELECT r.reviewer_id
                FROM Reviewer r
                JOIN Film_Reviewer fr ON r.reviewer_id = fr.reviewer_id
                WHERE fr.film_id = %s;
            """
            cursor.execute(query_reviews, (film_id,))
            reviews = cursor.fetchall()

            # Yorumcuları listeye çevir
            review_list = [r['reviewer_id'] for r in reviews]
            film['reviewers'] = review_list

            # JSON yanıtı (Artık içinde actors ve reviewers var)
            return jsonify(film)

    except ConnectionError as e:
        return jsonify({"error": str(e)}), 503
    except Exception as e:
        print(f"SQL Hata Detayı: {e}")
        return jsonify({
            "error": "Veritabanı sorgusu başarısız oldu.",
            "details": str(e)
        }), 500
    


# 5. UPDATE (PUT) - Film Güncelleme
@film_bp.route('/films/<int:film_id>', methods=['PUT'])
def update_film(film_id):
    """Var olan bir filmin bilgilerini günceller."""
    try:
        data = request.get_json()
        
        # Frontend'den gelen verileri alıyoruz
        title = data.get('title')
        year = data.get('year')
        imdb_rating = data.get('imdb_rating')
        runtime = data.get('runtime')
        budget = data.get('budget')
        gross = data.get('gross')
        
        # --- VALIDATION (Doğrulama) KISMI ---
        # Title boş mu? (Hem None kontrolü hem de boş tırnak "" kontrolü)
        if not title or title.strip() == "":
            return jsonify({"error": "Film başlığı boş bırakılamaz!"}), 400
            
        # Year boş mu?
        if not year:
             return jsonify({"error": "Yıl alanı boş bırakılamaz!"}), 400

        # Kar (Profit) hesabı: Backend tarafında otomatik yapalım
        # Profit = Gross - Budget
        profit = None
        if budget is not None and gross is not None:
             # Gelen veri string olabilir, int'e çevirip işlem yapalım
            try:
                profit = int(gross) - int(budget)
            except ValueError:
                profit = 0

        # Veritabanı Bağlantısı
        with get_db_connection() as conn:
                
                cursor = conn.cursor()
                try:
                    # SQL UPDATE Sorgusu
                    update_query = """
                        UPDATE Film 
                        SET title = %s, 
                            year = %s, 
                            imdb_rating = %s,
                            runtime = %s,
                            budget = %s,
                            gross = %s,
                            profit = %s
                        WHERE film_id = %s
                    """
                    cursor.execute(update_query, (title, year, imdb_rating, runtime, budget, gross, profit, film_id))
                    conn.commit() # Hata yoksa kaydet

                    if cursor.rowcount == 0:
                        return jsonify({"error": "Güncellenecek kayıt bulunamadı veya veri değişmedi."}), 404

                    return jsonify({"message": "Film başarıyla güncellendi.", "id": film_id})

                except Exception as sql_err:
                    conn.rollback() # HATA OLURSA GERİ AL
                    raise sql_err # Hatayı dışarıdaki except bloğuna fırlat

    except Exception as e:
        print(f"Update Hatası: {e}")
        # Hata tipine göre mesaj verilebilir
        if "Incorrect integer value" in str(e):
            return jsonify({"error": "Lütfen sayısal alanlara geçerli sayılar giriniz."}), 400
        return jsonify({"error": "Güncelleme başarısız.", "details": str(e)}), 500

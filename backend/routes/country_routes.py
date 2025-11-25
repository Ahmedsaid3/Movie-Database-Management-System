from flask import Blueprint, jsonify, current_app, request

country_bp = Blueprint('countries', __name__)

def get_db_connection():
    db_pool = getattr(current_app, 'db_pool', None)
    if not db_pool:
        return None
    return db_pool.get_connection()


# ---------------------------------------------------------
# 1. GET — Tüm Ülkeleri Listele (/countries)
# ---------------------------------------------------------
@country_bp.route('/countries', methods=['GET'])
def get_all_countries():
    """
    Country tablosundaki tüm ülkeleri listeler.
    Filtreleme + Pagination destekli.
    """
    try:
        conn = get_db_connection()
        if not conn:
            return jsonify({"message": "Database connection failed."}), 503

        # Pagination
        page = int(request.args.get('page', 1))
        size = int(request.args.get('size', 20))
        offset = (page - 1) * size

        # Filtre parametreleri
        continent = request.args.get('continent', None)
        dev = request.args.get('dev', None)
        code = request.args.get('code', None)

        base_query = """
            SELECT 
                country_id,
                country_code,
                population,
                continent,
                development_level,
                location_link
            FROM Country
            WHERE 1=1
        """

        params = []

        if continent:
            base_query += " AND continent = %s"
            params.append(continent)

        if dev:
            base_query += " AND development_level = %s"
            params.append(dev)

        if code:
            base_query += " AND country_code LIKE %s"
            params.append(f"%{code}%")

        # Limit & offset ekle
        base_query += " LIMIT %s OFFSET %s"
        params.extend([size, offset])

        with conn:
            cursor = conn.cursor(dictionary=True)
            cursor.execute(base_query, params)
            countries = cursor.fetchall()

            # toplam kayıt
            cursor.execute("SELECT COUNT(*) AS total FROM Country;")
            total = cursor.fetchone()['total']

        return jsonify({
            "page": page,
            "size": size,
            "total": total,
            "data": countries
        })

    except Exception as e:
        print("SQL ERROR:", e)
        return jsonify({"error": str(e)}), 500



# ---------------------------------------------------------
# 2. GET — Tek Ülke Bilgisi + İlişkili Filmler (/countries/<id>)
# ---------------------------------------------------------
@country_bp.route('/countries/<int:country_id>', methods=['GET'])
def get_country_by_id(country_id):
    try:
        conn = get_db_connection()
        if not conn:
            return jsonify({"message": "Database connection failed."}), 503

        with conn:
            cursor = conn.cursor(dictionary=True)

            country_query = """
                SELECT 
                    country_id, 
                    country_code,
                    population,
                    continent,
                    development_level,
                    location_link
                FROM Country
                WHERE country_id = %s;
            """

            cursor.execute(country_query, (country_id,))
            country = cursor.fetchone()

            if not country:
                return jsonify({"message": "Country not found"}), 404

            film_query = """
                SELECT f.film_id, f.title, f.year, f.imdb_rating
                FROM Film f
                JOIN Country_Film cf ON cf.film_id = f.film_id
                WHERE cf.country_id = %s;
            """
            cursor.execute(film_query, (country_id,))
            films = cursor.fetchall()

            country["films"] = films

            return jsonify(country)

    except Exception as e:
        print("SQL ERROR:", e)
        return jsonify({"error": str(e)}), 500

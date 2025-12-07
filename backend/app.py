# /backend/app.py (GÜNCELLENMİŞ)
from flask import Flask
from flask_cors import CORS
from db_config import get_db_pool # Artık init_db yerine get_db_pool kullanıyoruz
from routes.film_routes import film_bp
# Diğer ekip üyelerinin rotalarını da buraya import edin (örnek olarak yorum satırında)
from routes.actor_routes import actor_bp
# from routes.actor_routes import actor_bp 
from routes.director_routes import director_bp
from routes.reviewer_routes import reviewer_bp
from routes.country_routes import country_bp


app = Flask(__name__)
CORS(app)
# Uygulama başlangıcında havuzu al
global_db_pool = get_db_pool() 
if global_db_pool:
    app.extensions = getattr(app, "extensions", {})
    app.extensions['mysqlpool'] = global_db_pool
    app.db_pool = global_db_pool
# app.db_pool = global_db_pool # Havuzu app nesnesine ekle (kolay erişim için)

# Rotaları kaydetme ve çalıştırma kısmı aynı kalır.
app.register_blueprint(film_bp, url_prefix='/api')
app.register_blueprint(actor_bp, url_prefix='/api')
app.register_blueprint(country_bp, url_prefix='/api')
app.register_blueprint(director_bp, url_prefix='/api')
app.register_blueprint(reviewer_bp, url_prefix='/api')

from flask import render_template

@app.route('/countries')
def countries_page():
    return render_template('country_list.html')


if __name__ == '__main__':
    if global_db_pool:
        app.run(debug=True)
    else:
        print("Uygulama, veritabanı bağlantı hatası nedeniyle başlatılamadı.")
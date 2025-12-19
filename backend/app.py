from flask import Flask, render_template
from flask_cors import CORS
from flask_login import LoginManager
from db_config import get_db_pool

# Route Dosyalarını Import Etme
from routes.film_routes import film_bp
from routes.actor_routes import actor_bp
from routes.director_routes import director_bp
from routes.reviewer_routes import reviewer_bp
from routes.country_routes import country_bp
from routes.favorite_routes import favorite_bp 
from routes.dashboard_routes import dashboard_bp # <--- YENİ EKLENDİ

# Auth System
from auth_routes import auth_bp, User

import os

# Template Klasörünü Ayarlama
base_dir = os.path.abspath(os.path.dirname(__file__))
template_dir = os.path.join(base_dir, '..', 'frontend', 'templates')

app = Flask(__name__, template_folder=template_dir)
CORS(app)

# --- Configuration ---
app.secret_key = 'super_secret_key_for_session_security'

# --- Database Connection ---
global_db_pool = get_db_pool() 
if global_db_pool:
    app.extensions = getattr(app, "extensions", {})
    app.extensions['mysqlpool'] = global_db_pool
    app.db_pool = global_db_pool

# --- Login Manager ---
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login_page'

@login_manager.user_loader
def load_user(user_id):
    conn = None
    try:
        conn = app.db_pool.get_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM User WHERE user_id = %s", (user_id,))
        user_data = cursor.fetchone()
        if user_data:
            return User(id=user_data['user_id'], username=user_data['username'], role=user_data['role'])
        return None
    except Exception as e:
        print(f"Error loading user: {e}")
        return None
    finally:
        if conn: conn.close()

# --- Register Blueprints (API Rotaları) ---
app.register_blueprint(auth_bp)
app.register_blueprint(film_bp, url_prefix='/api')
app.register_blueprint(actor_bp, url_prefix='/api')
app.register_blueprint(country_bp, url_prefix='/api')
app.register_blueprint(director_bp, url_prefix='/api')
app.register_blueprint(reviewer_bp, url_prefix='/api')
app.register_blueprint(favorite_bp, url_prefix='/api')
app.register_blueprint(dashboard_bp, url_prefix='/api') # <--- YENİ EKLENDİ

# --- Frontend Sayfa Rotaları ---

@app.route('/login')
def login_page():
    return render_template('login.html')

@app.route('/register')
def register_page():
    return render_template('register.html')

@app.route('/')
def home():
    return render_template('index.html') # <--- GÜNCELLENDİ: Artık Dashboard açılıyor

@app.route('/actors')
def actors_page():
    return render_template('actor_list.html')

@app.route('/films')
def films_page():
    return render_template('film_list.html')

@app.route('/countries')
def countries_page():
    return render_template('country_list.html')

@app.route('/directors')
def directors_page():
    return render_template('director_list.html')

@app.route('/reviewers')
def reviewers_page():
    return render_template('reviewer_list.html')

@app.route('/favorites')
def favorites_page():
    return render_template('favorites.html')

@app.route('/api/check-auth')
def check_auth():
    from flask_login import current_user
    return {"is_logged_in": current_user.is_authenticated}

if __name__ == '__main__':
    app.run(debug=True)
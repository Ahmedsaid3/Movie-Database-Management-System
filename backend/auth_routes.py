from flask import Blueprint, request, jsonify, current_app, session
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required, current_user
from werkzeug.security import check_password_hash, generate_password_hash

auth_bp = Blueprint('auth', __name__)

# --- USER MODELİ (Flask-Login İçin) ---
class User(UserMixin):
    def __init__(self, id, username, role):
        self.id = id
        self.username = username
        self.role = role

# --- DATABASE YARDIMCISI ---
def get_db():
    return current_app.db_pool.get_connection()

# --- LOGIN ROTASI ---
@auth_bp.route('/api/login', methods=['POST'])
def login():
    data = request.get_json()
    username = data.get('username')
    password = data.get('password')

    try:
        conn = get_db()
        cursor = conn.cursor(dictionary=True)
        
        # Kullanıcıyı bul
        cursor.execute("SELECT * FROM User WHERE username = %s", (username,))
        user_data = cursor.fetchone()
        
        cursor.close()
        conn.close()

        # Şifre Kontrolü
        if user_data and check_password_hash(user_data['password_hash'], password):
            # User nesnesi oluştur ve giriş yap
            user = User(id=user_data['user_id'], username=user_data['username'], role=user_data['role'])
            login_user(user)
            return jsonify({"message": "Login successful", "username": username, "role": user_data['role']})
        
        return jsonify({"error": "Invalid username or password"}), 401

    except Exception as e:
        return jsonify({"error": str(e)}), 500

# --- LOGOUT ROTASI ---
@auth_bp.route('/api/logout', methods=['POST'])
@login_required
def logout():
    logout_user()
    return jsonify({"message": "Logged out successfully"})

# --- CHECK AUTH ROTASI (Frontend Kontrolü İçin) ---
@auth_bp.route('/api/check-auth', methods=['GET'])
def check_auth():
    if current_user.is_authenticated:
        return jsonify({"is_logged_in": True, "username": current_user.username, "role": current_user.role})
    return jsonify({"is_logged_in": False})


@auth_bp.route('/api/register', methods=['POST'])
def register():
    data = request.get_json()
    username = data.get('username')
    password = data.get('password')

    if not username or not password:
        return jsonify({"error": "Username and password are required"}), 400

    try:
        conn = get_db()
        cursor = conn.cursor(dictionary=True)

        # 1. Kullanıcı adı zaten var mı kontrol et
        cursor.execute("SELECT user_id FROM User WHERE username = %s", (username,))
        if cursor.fetchone():
            cursor.close()
            conn.close()
            return jsonify({"error": "Username already exists"}), 409

        # 2. Şifreyi Hashle ve Kaydet (Varsayılan rol: 'user')
        hashed_password = generate_password_hash(password)
        
        cursor.execute(
            "INSERT INTO User (username, password_hash, role) VALUES (%s, %s, %s)", 
            (username, hashed_password, 'user') # <-- Standart kullanıcı
        )
        conn.commit()
        
        cursor.close()
        conn.close()

        return jsonify({"message": "User registered successfully"}), 201

    except Exception as e:
        return jsonify({"error": str(e)}), 500
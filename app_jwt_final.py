from flask import Flask, jsonify, request
from flask_cors import CORS
from datetime import datetime, timedelta
import jwt
import bcrypt
import psycopg2
from psycopg2.extras import RealDictCursor
from functools import wraps
import os

app = Flask(__name__)
CORS(app)

# Configuración
app.config['SECRET_KEY'] = 's3cr3t0-k3y-c4mb14r-3n-pr0ducc10n'
app.config['JWT_SECRET_KEY'] = 'jwt-s3cr3t0-c4mb14r'
app.config['JWT_ACCESS_TOKEN_EXPIRES'] = 3600
PORT = 5001

# Conexión a PostgreSQL (ajusta usuario si es necesario)
def get_db():
    return psycopg2.connect(
        host='localhost',
        database='gestion_cursos_dev',
        user=os.getenv('USER', 'yasminojeda'),
        password=''
    )

# Inicializar base de datos
def init_db():
    conn = get_db()
    cur = conn.cursor()
    cur.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id SERIAL PRIMARY KEY,
            email VARCHAR(120) UNIQUE NOT NULL,
            password_hash VARCHAR(255) NOT NULL,
            name VARCHAR(100),
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    cur.execute('''
        CREATE TABLE IF NOT EXISTS categorias (
            id SERIAL PRIMARY KEY,
            nombre VARCHAR(100) UNIQUE NOT NULL,
            descripcion TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    cur.execute('''
        CREATE TABLE IF NOT EXISTS cursos (
            id SERIAL PRIMARY KEY,
            nombre VARCHAR(200) NOT NULL,
            descripcion TEXT,
            precio DECIMAL(10,2) NOT NULL,
            categoria_id INTEGER REFERENCES categorias(id),
            user_id INTEGER REFERENCES users(id),
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    # Insertar categorías por defecto
    categorias_default = ['Programación', 'Diseño', 'Marketing', 'Data Science', 'IA']
    for cat in categorias_default:
        cur.execute("INSERT INTO categorias (nombre) SELECT %s WHERE NOT EXISTS (SELECT 1 FROM categorias WHERE nombre=%s)", (cat, cat))
    conn.commit()
    cur.close()
    conn.close()
    print("✅ Base de datos lista")

# Autenticación
def hash_password(pwd):
    return bcrypt.hashpw(pwd.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

def verify_password(pwd, hashed):
    return bcrypt.checkpw(pwd.encode('utf-8'), hashed.encode('utf-8'))

def generate_token(user_id, email):
    payload = {
        'user_id': user_id,
        'email': email,
        'exp': datetime.utcnow() + timedelta(seconds=app.config['JWT_ACCESS_TOKEN_EXPIRES'])
    }
    return jwt.encode(payload, app.config['JWT_SECRET_KEY'], algorithm='HS256')

def verify_token(token):
    try:
        return jwt.decode(token, app.config['JWT_SECRET_KEY'], algorithms=['HS256'])
    except:
        return None

def token_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        auth = request.headers.get('Authorization', '')
        token = auth.replace('Bearer ', '')
        if not token:
            return jsonify({'success': False, 'error': 'Token requerido'}), 401
        payload = verify_token(token)
        if not payload:
            return jsonify({'success': False, 'error': 'Token inválido'}), 401
        return f(*args, **kwargs)
    return decorated

# Endpoints públicos
@app.route('/api/auth/register', methods=['POST'])
def register():
    data = request.get_json()
    email, password, name = data.get('email'), data.get('password'), data.get('name')
    if not email or not password:
        return jsonify({'success': False, 'error': 'Email y contraseña requeridos'}), 400
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT id FROM users WHERE email=%s", (email,))
    if cur.fetchone():
        cur.close(); conn.close()
        return jsonify({'success': False, 'error': 'Email ya registrado'}), 400
    pwd_hash = hash_password(password)
    cur.execute("INSERT INTO users (email, password_hash, name) VALUES (%s,%s,%s) RETURNING id", (email, pwd_hash, name))
    user_id = cur.fetchone()[0]
    conn.commit()
    cur.close(); conn.close()
    token = generate_token(user_id, email)
    return jsonify({'success': True, 'token': token, 'user': {'id': user_id, 'email': email, 'name': name}}), 201

@app.route('/api/auth/login', methods=['POST'])
def login():
    data = request.get_json()
    email, password = data.get('email'), data.get('password')
    conn = get_db()
    cur = conn.cursor(cursor_factory=RealDictCursor)
    cur.execute("SELECT * FROM users WHERE email=%s", (email,))
    user = cur.fetchone()
    cur.close(); conn.close()
    if not user or not verify_password(password, user['password_hash']):
        return jsonify({'success': False, 'error': 'Credenciales inválidas'}), 401
    token = generate_token(user['id'], user['email'])
    return jsonify({'success': True, 'token': token, 'user': {'id': user['id'], 'email': user['email'], 'name': user['name']}}), 200

@app.route('/api/auth/me', methods=['GET'])
@token_required
def me():
    auth = request.headers.get('Authorization', '')
    token = auth.replace('Bearer ', '')
    payload = verify_token(token)
    conn = get_db()
    cur = conn.cursor(cursor_factory=RealDictCursor)
    cur.execute("SELECT id, email, name, created_at FROM users WHERE id=%s", (payload['user_id'],))
    user = cur.fetchone()
    cur.close(); conn.close()
    return jsonify({'success': True, 'user': user}), 200

# Endpoints de cursos
@app.route('/api/cursos', methods=['GET'])
def listar_cursos():
    conn = get_db()
    cur = conn.cursor(cursor_factory=RealDictCursor)
    cur.execute('''
        SELECT c.*, cat.nombre as categoria_nombre, u.name as autor
        FROM cursos c
        LEFT JOIN categorias cat ON c.categoria_id = cat.id
        LEFT JOIN users u ON c.user_id = u.id
        ORDER BY c.created_at DESC
    ''')
    cursos = cur.fetchall()
    cur.close(); conn.close()
    for c in cursos:
        if c.get('precio'): c['precio'] = float(c['precio'])
    return jsonify({'success': True, 'data': cursos, 'count': len(cursos)}), 200

@app.route('/api/cursos', methods=['POST'])
@token_required
def crear_curso():
    data = request.get_json()
    auth = request.headers.get('Authorization', '')
    token = auth.replace('Bearer ', '')
    payload = verify_token(token)
    nombre = data.get('nombre')
    precio = data.get('precio')
    if not nombre or not precio:
        return jsonify({'success': False, 'error': 'Nombre y precio requeridos'}), 400
    conn = get_db()
    cur = conn.cursor()
    cur.execute('''
        INSERT INTO cursos (nombre, descripcion, precio, categoria_id, user_id)
        VALUES (%s, %s, %s, %s, %s) RETURNING id
    ''', (nombre, data.get('descripcion', ''), precio, data.get('categoria_id'), payload['user_id']))
    curso_id = cur.fetchone()[0]
    conn.commit()
    cur.close(); conn.close()
    return jsonify({'success': True, 'message': 'Curso creado', 'id': curso_id}), 201

@app.route('/api/cursos/<int:id>', methods=['PUT'])
@token_required
def actualizar_curso(id):
    data = request.get_json()
    conn = get_db()
    cur = conn.cursor()
    cur.execute('''
        UPDATE cursos SET nombre=%s, descripcion=%s, precio=%s, categoria_id=%s
        WHERE id=%s
    ''', (data.get('nombre'), data.get('descripcion'), data.get('precio'), data.get('categoria_id'), id))
    conn.commit()
    cur.close(); conn.close()
    return jsonify({'success': True, 'message': 'Curso actualizado'}), 200

@app.route('/api/cursos/<int:id>', methods=['DELETE'])
@token_required
def eliminar_curso(id):
    conn = get_db()
    cur = conn.cursor()
    cur.execute("DELETE FROM cursos WHERE id=%s", (id,))
    conn.commit()
    cur.close(); conn.close()
    return jsonify({'success': True, 'message': 'Curso eliminado'}), 200

# Endpoints de categorías
@app.route('/api/categorias', methods=['GET'])
def listar_categorias():
    conn = get_db()
    cur = conn.cursor(cursor_factory=RealDictCursor)
    cur.execute("SELECT * FROM categorias ORDER BY nombre")
    cats = cur.fetchall()
    cur.close(); conn.close()
    return jsonify({'success': True, 'data': cats}), 200

@app.route('/api/categorias', methods=['POST'])
@token_required
def crear_categoria():
    data = request.get_json()
    nombre = data.get('nombre')
    if not nombre:
        return jsonify({'success': False, 'error': 'Nombre requerido'}), 400
    conn = get_db()
    cur = conn.cursor()
    cur.execute("INSERT INTO categorias (nombre, descripcion) VALUES (%s, %s) ON CONFLICT (nombre) DO NOTHING RETURNING id", (nombre, data.get('descripcion', '')))
    result = cur.fetchone()
    conn.commit()
    cur.close(); conn.close()
    if result:
        return jsonify({'success': True, 'message': 'Categoría creada', 'id': result[0]}), 201
    return jsonify({'success': False, 'error': 'Ya existe'}), 400

@app.route('/health')
def health():
    return jsonify({'status': 'ok', 'version': '2.0-jwt'})

@app.route('/')
def home():
    return jsonify({
        'api': 'Gestión de Cursos v2.0',
        'auth': 'JWT',
        'endpoints': {
            'register': 'POST /api/auth/register',
            'login': 'POST /api/auth/login',
            'me': 'GET /api/auth/me (token)',
            'cursos': 'GET /api/cursos',
            'crear_curso': 'POST /api/cursos (token)',
            'categorias': 'GET /api/categorias'
        }
    })

if __name__ == '__main__':
    init_db()
    print("\n" + "="*50)
    print("🚀 API JWT funcionando en http://localhost:" + str(PORT))
    print("="*50)
    app.run(host='0.0.0.0', port=PORT, debug=True)

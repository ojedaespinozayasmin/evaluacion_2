from flask import Flask, jsonify, request
from flask_cors import CORS
from datetime import datetime, timedelta
import jwt
import bcrypt
import os
from dotenv import load_dotenv
import psycopg2
from psycopg2.extras import RealDictCursor
from functools import wraps

load_dotenv()

app = Flask(__name__)
CORS(app)

# Configuración
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'dev-secret')
app.config['JWT_SECRET_KEY'] = os.getenv('JWT_SECRET_KEY', 'jwt-secret')
app.config['JWT_ACCESS_TOKEN_EXPIRES'] = int(os.getenv('JWT_ACCESS_TOKEN_EXPIRES', 3600))

# Puerto fijo 5001 para evitar conflicto con AirPlay
PORT = 5001

# Conexión a PostgreSQL
def get_db():
    try:
        conn = psycopg2.connect(
            host='localhost',
            database='gestion_cursos_dev',
            user=os.getenv('USER', 'yasminojeda'),
            password=''
        )
        return conn
    except Exception as e:
        print(f"Error de conexión: {e}")
        return None

# Inicializar base de datos
def init_db():
    conn = get_db()
    if not conn:
        print("❌ No se pudo conectar a PostgreSQL")
        return False
    
    cur = conn.cursor()
    
    # Crear tabla de usuarios
    cur.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id SERIAL PRIMARY KEY,
            email VARCHAR(120) UNIQUE NOT NULL,
            password_hash VARCHAR(255) NOT NULL,
            name VARCHAR(100),
            is_active BOOLEAN DEFAULT TRUE,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    # Crear tabla de categorías
    cur.execute("""
        CREATE TABLE IF NOT EXISTS categorias (
            id SERIAL PRIMARY KEY,
            nombre VARCHAR(100) UNIQUE NOT NULL,
            descripcion TEXT,
            fecha_creacion TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    # Crear tabla de cursos
    cur.execute("""
        CREATE TABLE IF NOT EXISTS cursos (
            id SERIAL PRIMARY KEY,
            nombre VARCHAR(200) NOT NULL,
            descripcion TEXT,
            precio DECIMAL(10,2) NOT NULL,
            categoria_id INTEGER REFERENCES categorias(id),
            user_id INTEGER REFERENCES users(id),
            fecha_creacion TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            fecha_actualizacion TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    # Insertar categorías por defecto
    categorias = ['Programación', 'Diseño', 'Marketing', 'Data Science', 'Inteligencia Artificial']
    for cat in categorias:
        cur.execute("INSERT INTO categorias (nombre) VALUES (%s) ON CONFLICT (nombre) DO NOTHING", (cat,))
    
    conn.commit()
    cur.close()
    conn.close()
    print("✅ Base de datos inicializada correctamente")
    return True

# Funciones de autenticación
def hash_password(password):
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(password.encode('utf-8'), salt).decode('utf-8')

def verify_password(password, password_hash):
    return bcrypt.checkpw(password.encode('utf-8'), password_hash.encode('utf-8'))

def generate_token(user_id, email):
    payload = {
        'user_id': user_id,
        'email': email,
        'exp': datetime.utcnow() + timedelta(seconds=app.config['JWT_ACCESS_TOKEN_EXPIRES']),
        'iat': datetime.utcnow()
    }
    return jwt.encode(payload, app.config['JWT_SECRET_KEY'], algorithm='HS256')

def verify_token(token):
    try:
        payload = jwt.decode(token, app.config['JWT_SECRET_KEY'], algorithms=['HS256'])
        return payload
    except jwt.ExpiredSignatureError:
        return None
    except jwt.InvalidTokenError:
        return None

def token_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        token = request.headers.get('Authorization', '')
        if token.startswith('Bearer '):
            token = token[7:]
        
        if not token:
            return jsonify({'success': False, 'error': 'Token requerido'}), 401
        
        payload = verify_token(token)
        if not payload:
            return jsonify({'success': False, 'error': 'Token inválido o expirado'}), 401
        
        return f(*args, **kwargs)
    return decorated

# Rutas de autenticación
@app.route('/api/auth/register', methods=['POST'])
def register():
    try:
        data = request.get_json()
        email = data.get('email')
        password = data.get('password')
        name = data.get('name')
        
        if not email or not password:
            return jsonify({'success': False, 'error': 'Email y contraseña requeridos'}), 400
        
        conn = get_db()
        if not conn:
            return jsonify({'success': False, 'error': 'Error de base de datos'}), 500
        
        cur = conn.cursor()
        
        # Verificar si ya existe
        cur.execute("SELECT id FROM users WHERE email = %s", (email,))
        if cur.fetchone():
            cur.close()
            conn.close()
            return jsonify({'success': False, 'error': 'Email ya registrado'}), 400
        
        # Crear usuario
        password_hash = hash_password(password)
        cur.execute(
            "INSERT INTO users (email, password_hash, name) VALUES (%s, %s, %s) RETURNING id",
            (email, password_hash, name)
        )
        user_id = cur.fetchone()[0]
        conn.commit()
        
        token = generate_token(user_id, email)
        
        cur.close()
        conn.close()
        
        return jsonify({
            'success': True,
            'message': 'Usuario registrado exitosamente',
            'token': token,
            'user': {'id': user_id, 'email': email, 'name': name}
        }), 201
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/auth/login', methods=['POST'])
def login():
    try:
        data = request.get_json()
        email = data.get('email')
        password = data.get('password')
        
        if not email or not password:
            return jsonify({'success': False, 'error': 'Email y contraseña requeridos'}), 400
        
        conn = get_db()
        if not conn:
            return jsonify({'success': False, 'error': 'Error de base de datos'}), 500
        
        cur = conn.cursor(cursor_factory=RealDictCursor)
        cur.execute("SELECT * FROM users WHERE email = %s", (email,))
        user = cur.fetchone()
        
        if not user or not verify_password(password, user['password_hash']):
            cur.close()
            conn.close()
            return jsonify({'success': False, 'error': 'Credenciales inválidas'}), 401
        
        token = generate_token(user['id'], user['email'])
        
        cur.close()
        conn.close()
        
        return jsonify({
            'success': True,
            'message': 'Login exitoso',
            'token': token,
            'user': {'id': user['id'], 'email': user['email'], 'name': user['name']}
        }), 200
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/auth/me', methods=['GET'])
@token_required
def me():
    try:
        token = request.headers.get('Authorization', '').replace('Bearer ', '')
        payload = verify_token(token)
        
        conn = get_db()
        cur = conn.cursor(cursor_factory=RealDictCursor)
        cur.execute("SELECT id, email, name, created_at FROM users WHERE id = %s", (payload['user_id'],))
        user = cur.fetchone()
        cur.close()
        conn.close()
        
        return jsonify({'success': True, 'user': user}), 200
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

# Rutas de cursos
@app.route('/api/cursos', methods=['GET'])
def listar_cursos():
    try:
        conn = get_db()
        cur = conn.cursor(cursor_factory=RealDictCursor)
        cur.execute("""
            SELECT c.*, cat.nombre as categoria_nombre,
                   u.name as autor_nombre
            FROM cursos c
            LEFT JOIN categorias cat ON c.categoria_id = cat.id
            LEFT JOIN users u ON c.user_id = u.id
            ORDER BY c.fecha_creacion DESC
        """)
        cursos = cur.fetchall()
        cur.close()
        conn.close()
        
        # Convertir Decimal a float para JSON
        for curso in cursos:
            if curso.get('precio'):
                curso['precio'] = float(curso['precio'])
        
        return jsonify({'success': True, 'data': cursos, 'count': len(cursos)}), 200
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/cursos', methods=['POST'])
@token_required
def crear_curso():
    try:
        data = request.get_json()
        token = request.headers.get('Authorization', '').replace('Bearer ', '')
        payload = verify_token(token)
        
        nombre = data.get('nombre')
        descripcion = data.get('descripcion', '')
        precio = data.get('precio')
        categoria_id = data.get('categoria_id')
        
        if not nombre or not precio:
            return jsonify({'success': False, 'error': 'Nombre y precio requeridos'}), 400
        
        conn = get_db()
        cur = conn.cursor()
        cur.execute("""
            INSERT INTO cursos (nombre, descripcion, precio, categoria_id, user_id)
            VALUES (%s, %s, %s, %s, %s) RETURNING id
        """, (nombre, descripcion, precio, categoria_id, payload['user_id']))
        
        curso_id = cur.fetchone()[0]
        conn.commit()
        cur.close()
        conn.close()
        
        return jsonify({'success': True, 'message': 'Curso creado', 'id': curso_id}), 201
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/cursos/<int:id>', methods=['PUT'])
@token_required
def actualizar_curso(id):
    try:
        data = request.get_json()
        
        conn = get_db()
        cur = conn.cursor()
        cur.execute("""
            UPDATE cursos 
            SET nombre = %s, descripcion = %s, precio = %s, categoria_id = %s,
                fecha_actualizacion = CURRENT_TIMESTAMP
            WHERE id = %s
        """, (data.get('nombre'), data.get('descripcion'), data.get('precio'), 
              data.get('categoria_id'), id))
        
        conn.commit()
        cur.close()
        conn.close()
        
        return jsonify({'success': True, 'message': 'Curso actualizado'}), 200
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/cursos/<int:id>', methods=['DELETE'])
@token_required
def eliminar_curso(id):
    try:
        conn = get_db()
        cur = conn.cursor()
        cur.execute("DELETE FROM cursos WHERE id = %s", (id,))
        conn.commit()
        cur.close()
        conn.close()
        
        return jsonify({'success': True, 'message': 'Curso eliminado'}), 200
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

# Rutas de categorías
@app.route('/api/categorias', methods=['GET'])
def listar_categorias():
    try:
        conn = get_db()
        cur = conn.cursor(cursor_factory=RealDictCursor)
        cur.execute("SELECT * FROM categorias ORDER BY nombre")
        categorias = cur.fetchall()
        cur.close()
        conn.close()
        
        return jsonify({'success': True, 'data': categorias}), 200
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/categorias', methods=['POST'])
@token_required
def crear_categoria():
    try:
        data = request.get_json()
        nombre = data.get('nombre')
        descripcion = data.get('descripcion', '')
        
        if not nombre:
            return jsonify({'success': False, 'error': 'Nombre requerido'}), 400
        
        conn = get_db()
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO categorias (nombre, descripcion) VALUES (%s, %s) ON CONFLICT (nombre) DO NOTHING RETURNING id",
            (nombre, descripcion)
        )
        result = cur.fetchone()
        conn.commit()
        cur.close()
        conn.close()
        
        if result:
            return jsonify({'success': True, 'message': 'Categoría creada', 'id': result[0]}), 201
        else:
            return jsonify({'success': False, 'error': 'La categoría ya existe'}), 400
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

# Health check
@app.route('/health')
def health():
    return jsonify({'status': 'ok', 'message': 'API v2.0 funcionando'})

@app.route('/')
def index():
    return jsonify({
        'message': 'API Gestión de Cursos v2.0 con JWT',
        'version': '2.0.0',
        'port': PORT,
        'endpoints': {
            'auth': {
                'POST /api/auth/register': 'Registrar usuario',
                'POST /api/auth/login': 'Iniciar sesión',
                'GET /api/auth/me': 'Mi perfil (requiere token)'
            },
            'cursos': {
                'GET /api/cursos': 'Listar cursos',
                'POST /api/cursos': 'Crear curso (requiere token)',
                'PUT /api/cursos/<id>': 'Actualizar curso (requiere token)',
                'DELETE /api/cursos/<id>': 'Eliminar curso (requiere token)'
            },
            'categorias': {
                'GET /api/categorias': 'Listar categorías',
                'POST /api/categorias': 'Crear categoría (requiere token)'
            }
        }
    })

if __name__ == '__main__':
    print("\n" + "="*60)
    print("🚀 API Gestión de Cursos v2.0 con JWT")
    print("="*60)
    
    # Inicializar base de datos
    if init_db():
        print("\n✅ Base de datos lista")
    else:
        print("\n❌ Error con la base de datos")
        exit(1)
    
    print("\n📝 Endpoints disponibles:")
    print("  🔓 Públicos:")
    print("     POST /api/auth/register - Registrar usuario")
    print("     POST /api/auth/login    - Iniciar sesión")
    print("     GET  /api/cursos        - Listar cursos")
    print("     GET  /api/categorias    - Listar categorías")
    print("\n  🔒 Protegidos (requieren token):")
    print("     GET  /api/auth/me       - Mi perfil")
    print("     POST /api/cursos        - Crear curso")
    print("     PUT  /api/cursos/<id>   - Actualizar curso")
    print("     DELETE /api/cursos/<id> - Eliminar curso")
    print("     POST /api/categorias    - Crear categoría")
    print("="*60)
    print(f"\n🌐 Servidor corriendo en: http://localhost:{PORT}")
    print(f"📖 Documentación: http://localhost:{PORT}/")
    print("="*60 + "\n")
    
    app.run(host='0.0.0.0', port=PORT, debug=True)

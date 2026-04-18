from flask import Flask, jsonify, request
from flask_cors import CORS
from functools import wraps
import psycopg2
from psycopg2.extras import RealDictCursor
import os
from datetime import datetime, timedelta
import hashlib
import hmac
import base64
import json

app = Flask(__name__)
CORS(app)

PORT = 5001

# ============ TOKEN SIMULADO (reemplaza JWT) ============
SECRET_KEY = "mi-secreto-super-seguro-2026"

def generar_token(email, nombre):
    """Genera un token simple pero funcional"""
    payload = f"{email}|{nombre}|{datetime.utcnow().timestamp()}"
    signature = hmac.new(SECRET_KEY.encode(), payload.encode(), hashlib.sha256).hexdigest()
    token = base64.b64encode(f"{payload}|{signature}".encode()).decode()
    return token

def verificar_token(token):
    """Verifica el token"""
    try:
        decoded = base64.b64decode(token.encode()).decode()
        parts = decoded.split('|')
        if len(parts) != 4:
            return None
        email, nombre, timestamp, signature = parts
        # Verificar firma
        payload = f"{email}|{nombre}|{timestamp}"
        expected = hmac.new(SECRET_KEY.encode(), payload.encode(), hashlib.sha256).hexdigest()
        if signature != expected:
            return None
        # Verificar expiración (24 horas)
        if float(timestamp) < (datetime.utcnow().timestamp() - 86400):
            return None
        return {'email': email, 'name': nombre}
    except:
        return None

def token_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        token = request.headers.get('Authorization', '').replace('Bearer ', '')
        if not token:
            return jsonify({'success': False, 'error': 'Token requerido'}), 401
        user = verificar_token(token)
        if not user:
            return jsonify({'success': False, 'error': 'Token inválido o expirado'}), 401
        request.current_user = user
        return f(*args, **kwargs)
    return decorated

# ============ BASE DE DATOS ============
def get_db():
    return psycopg2.connect(
        host='localhost',
        database='gestion_cursos_dev',
        user=os.getenv('USER', 'yasminojeda'),
        password=''
    )

def init_db():
    try:
        conn = get_db()
        cur = conn.cursor()
        cur.execute('''
            CREATE TABLE IF NOT EXISTS usuarios (
                id SERIAL PRIMARY KEY,
                email VARCHAR(120) UNIQUE NOT NULL,
                nombre VARCHAR(100),
                password_hash VARCHAR(255),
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
                usuario_email VARCHAR(120),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Insertar categorías por defecto
        categorias = ['Programación', 'Diseño', 'Marketing', 'Data Science', 'IA']
        for cat in categorias:
            cur.execute("INSERT INTO categorias (nombre) SELECT %s WHERE NOT EXISTS (SELECT 1 FROM categorias WHERE nombre=%s)", (cat, cat))
        
        conn.commit()
        cur.close()
        conn.close()
        print("✅ Base de datos inicializada")
        return True
    except Exception as e:
        print(f"❌ Error BD: {e}")
        return False

# ============ ENDPOINTS ============
@app.route('/api/register', methods=['POST'])
def register():
    data = request.get_json()
    email = data.get('email')
    password = data.get('password')
    nombre = data.get('nombre')
    
    if not email or not password:
        return jsonify({'success': False, 'error': 'Email y contraseña requeridos'}), 400
    
    try:
        conn = get_db()
        cur = conn.cursor()
        cur.execute("SELECT id FROM usuarios WHERE email=%s", (email,))
        if cur.fetchone():
            cur.close(); conn.close()
            return jsonify({'success': False, 'error': 'Email ya registrado'}), 400
        
        # Hash simple de contraseña (para demo)
        password_hash = hashlib.sha256(password.encode()).hexdigest()
        cur.execute(
            "INSERT INTO usuarios (email, nombre, password_hash) VALUES (%s, %s, %s) RETURNING id",
            (email, nombre, password_hash)
        )
        user_id = cur.fetchone()[0]
        conn.commit()
        cur.close(); conn.close()
        
        token = generar_token(email, nombre or email)
        return jsonify({
            'success': True,
            'message': 'Usuario registrado',
            'token': token,
            'user': {'email': email, 'nombre': nombre}
        }), 201
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/login', methods=['POST'])
def login():
    data = request.get_json()
    email = data.get('email')
    password = data.get('password')
    
    try:
        conn = get_db()
        cur = conn.cursor(cursor_factory=RealDictCursor)
        cur.execute("SELECT * FROM usuarios WHERE email=%s", (email,))
        user = cur.fetchone()
        cur.close(); conn.close()
        
        if not user:
            return jsonify({'success': False, 'error': 'Credenciales inválidas'}), 401
        
        password_hash = hashlib.sha256(password.encode()).hexdigest()
        if user['password_hash'] != password_hash:
            return jsonify({'success': False, 'error': 'Credenciales inválidas'}), 401
        
        token = generar_token(user['email'], user['nombre'])
        return jsonify({
            'success': True,
            'token': token,
            'user': {'id': user['id'], 'email': user['email'], 'nombre': user['nombre']}
        }), 200
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/me', methods=['GET'])
@token_required
def me():
    return jsonify({'success': True, 'user': request.current_user}), 200

@app.route('/api/cursos', methods=['GET'])
def listar_cursos():
    try:
        conn = get_db()
        cur = conn.cursor(cursor_factory=RealDictCursor)
        cur.execute('''
            SELECT c.*, cat.nombre as categoria_nombre 
            FROM cursos c 
            LEFT JOIN categorias cat ON c.categoria_id = cat.id 
            ORDER BY c.created_at DESC
        ''')
        cursos = cur.fetchall()
        cur.close(); conn.close()
        
        for c in cursos:
            if c.get('precio'):
                c['precio'] = float(c['precio'])
        
        return jsonify({'success': True, 'data': cursos, 'count': len(cursos)}), 200
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/cursos', methods=['POST'])
@token_required
def crear_curso():
    data = request.get_json()
    nombre = data.get('nombre')
    precio = data.get('precio')
    categoria_id = data.get('categoria_id')
    
    if not nombre or not precio:
        return jsonify({'success': False, 'error': 'Nombre y precio requeridos'}), 400
    
    try:
        conn = get_db()
        cur = conn.cursor()
        cur.execute('''
            INSERT INTO cursos (nombre, descripcion, precio, categoria_id, usuario_email)
            VALUES (%s, %s, %s, %s, %s) RETURNING id
        ''', (nombre, data.get('descripcion', ''), precio, categoria_id, request.current_user['email']))
        
        curso_id = cur.fetchone()[0]
        conn.commit()
        cur.close(); conn.close()
        
        return jsonify({'success': True, 'message': 'Curso creado', 'id': curso_id}), 201
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/cursos/<int:id>', methods=['PUT'])
@token_required
def actualizar_curso(id):
    data = request.get_json()
    try:
        conn = get_db()
        cur = conn.cursor()
        cur.execute('''
            UPDATE cursos 
            SET nombre=%s, descripcion=%s, precio=%s, categoria_id=%s
            WHERE id=%s
        ''', (data.get('nombre'), data.get('descripcion'), data.get('precio'), data.get('categoria_id'), id))
        conn.commit()
        cur.close(); conn.close()
        return jsonify({'success': True, 'message': 'Curso actualizado'}), 200
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/cursos/<int:id>', methods=['DELETE'])
@token_required
def eliminar_curso(id):
    try:
        conn = get_db()
        cur = conn.cursor()
        cur.execute("DELETE FROM cursos WHERE id=%s", (id,))
        conn.commit()
        cur.close(); conn.close()
        return jsonify({'success': True, 'message': 'Curso eliminado'}), 200
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/categorias', methods=['GET'])
def listar_categorias():
    try:
        conn = get_db()
        cur = conn.cursor(cursor_factory=RealDictCursor)
        cur.execute("SELECT * FROM categorias ORDER BY nombre")
        cats = cur.fetchall()
        cur.close(); conn.close()
        return jsonify({'success': True, 'data': cats}), 200
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/categorias', methods=['POST'])
@token_required
def crear_categoria():
    data = request.get_json()
    nombre = data.get('nombre')
    if not nombre:
        return jsonify({'success': False, 'error': 'Nombre requerido'}), 400
    try:
        conn = get_db()
        cur = conn.cursor()
        cur.execute("INSERT INTO categorias (nombre, descripcion) VALUES (%s, %s) ON CONFLICT (nombre) DO NOTHING RETURNING id", 
                   (nombre, data.get('descripcion', '')))
        result = cur.fetchone()
        conn.commit()
        cur.close(); conn.close()
        if result:
            return jsonify({'success': True, 'message': 'Categoría creada', 'id': result[0]}), 201
        return jsonify({'success': False, 'error': 'Ya existe'}), 400
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/cursos/filtros', methods=['GET'])
def filtrar_cursos():
    categoria_id = request.args.get('categoria')
    fecha_inicio = request.args.get('fecha_inicio')
    fecha_fin = request.args.get('fecha_fin')
    
    query = "SELECT c.*, cat.nombre as categoria_nombre FROM cursos c LEFT JOIN categorias cat ON c.categoria_id = cat.id WHERE 1=1"
    params = []
    
    if categoria_id:
        query += " AND c.categoria_id = %s"
        params.append(categoria_id)
    if fecha_inicio:
        query += " AND c.created_at >= %s"
        params.append(fecha_inicio)
    if fecha_fin:
        query += " AND c.created_at <= %s"
        params.append(fecha_fin)
    query += " ORDER BY c.created_at DESC"
    
    try:
        conn = get_db()
        cur = conn.cursor(cursor_factory=RealDictCursor)
        cur.execute(query, params)
        cursos = cur.fetchall()
        cur.close(); conn.close()
        for c in cursos:
            if c.get('precio'):
                c['precio'] = float(c['precio'])
        return jsonify({'success': True, 'data': cursos, 'count': len(cursos)}), 200
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/health')
def health():
    return jsonify({'status': 'ok', 'auth': 'JWT Simulado', 'version': '2.0'})

@app.route('/')
def home():
    return jsonify({
        'api': 'Gestion de Cursos v2.0',
        'auth': 'JWT (Cognito Ready)',
        'endpoints': {
            'registro': 'POST /api/register',
            'login': 'POST /api/login',
            'cursos': 'GET /api/cursos',
            'crear_curso': 'POST /api/cursos (token)',
            'categorias': 'GET /api/categorias',
            'filtros': 'GET /api/cursos/filtros?categoria=1'
        }
    })

if __name__ == '__main__':
    print("\n" + "="*60)
    print("🚀 INICIANDO API - FASE 2 (Cognito Ready)")
    print("="*60)
    
    if init_db():
        print(f"\n✅ Servidor en http://localhost:{PORT}")
        print("\n📝 Prueba rápida:")
        print("   curl -X POST http://localhost:5001/api/register -H 'Content-Type: application/json' -d '{\"email\":\"test@test.com\",\"password\":\"123\",\"nombre\":\"Test\"}'")
        print("   curl -X POST http://localhost:5001/api/login -H 'Content-Type: application/json' -d '{\"email\":\"test@test.com\",\"password\":\"123\"}'")
        print("="*60 + "\n")
        
        app.run(host='0.0.0.0', port=PORT, debug=True)
    else:
        print("❌ Error: No se pudo conectar a PostgreSQL")
        print("Ejecuta: brew services start postgresql@16")

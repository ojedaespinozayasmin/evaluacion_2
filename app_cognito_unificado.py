from flask import Flask, jsonify, request, g
from flask_cors import CORS
from functools import wraps
import psycopg2
from psycopg2.extras import RealDictCursor
import os
from datetime import datetime, timedelta
import jwt

app = Flask(__name__)
CORS(app)

PORT = 5001

# ============ CONFIGURACIÓN COGNITO (SIMULADO) ============
USE_MOCK_COGNITO = True  # Cambiar a False cuando tengas AWS real
MOCK_SECRET = "mi-secreto-cognito-simulado"

class CognitoService:
    def register_user(self, email, password, name):
        """Registro simulado"""
        token = jwt.encode({
            'sub': email,
            'email': email,
            'name': name,
            'exp': datetime.utcnow() + timedelta(days=1)
        }, MOCK_SECRET, algorithm='HS256')
        return {'success': True, 'user_sub': email, 'token': token}
    
    def login_user(self, email, password):
        """Login simulado"""
        token = jwt.encode({
            'sub': email,
            'email': email,
            'exp': datetime.utcnow() + timedelta(hours=1)
        }, MOCK_SECRET, algorithm='HS256')
        return {'success': True, 'token': token}
    
    def verify_token(self, token):
        """Verificar token simulado"""
        try:
            payload = jwt.decode(token, MOCK_SECRET, algorithms=['HS256'])
            return {'success': True, 'user': payload}
        except:
            return {'success': False, 'error': 'Token inválido'}

cognito = CognitoService()

# ============ BASE DE DATOS ============
def get_db():
    return psycopg2.connect(
        host='localhost',
        database='gestion_cursos_dev',
        user=os.getenv('USER', 'yasminojeda'),
        password=''
    )

def init_db():
    conn = get_db()
    cur = conn.cursor()
    cur.execute('''
        CREATE TABLE IF NOT EXISTS users_cognito (
            id SERIAL PRIMARY KEY,
            email VARCHAR(120) UNIQUE NOT NULL,
            name VARCHAR(100),
            cognito_sub VARCHAR(255),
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
            user_email VARCHAR(120),
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Insertar categorías por defecto
    categorias = ['Programación', 'Diseño', 'Marketing', 'Data Science', 'Inteligencia Artificial']
    for cat in categorias:
        cur.execute("INSERT INTO categorias (nombre) SELECT %s WHERE NOT EXISTS (SELECT 1 FROM categorias WHERE nombre=%s)", (cat, cat))
    
    conn.commit()
    cur.close()
    conn.close()
    print("✅ Base de datos lista")

# ============ MIDDLEWARE COGNITO ============
def token_required_cognito(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        token = request.headers.get('Authorization', '').replace('Bearer ', '')
        if not token:
            return jsonify({'success': False, 'error': 'Token requerido'}), 401
        
        result = cognito.verify_token(token)
        if not result['success']:
            return jsonify({'success': False, 'error': 'Token inválido o expirado'}), 401
        
        g.current_user = result['user']
        return f(*args, **kwargs)
    return decorated

# ============ ENDPOINTS COGNITO ============
@app.route('/api/cognito/register', methods=['POST'])
def cognito_register():
    data = request.get_json()
    email = data.get('email')
    password = data.get('password')
    name = data.get('name')
    
    if not email or not password:
        return jsonify({'success': False, 'error': 'Email y contraseña requeridos'}), 400
    
    result = cognito.register_user(email, password, name)
    if result['success']:
        return jsonify({
            'success': True,
            'message': 'Usuario registrado con Cognito',
            'token': result.get('token'),
            'user': {'email': email, 'name': name}
        }), 201
    return jsonify({'success': False, 'error': result.get('error')}), 400

@app.route('/api/cognito/login', methods=['POST'])
def cognito_login():
    data = request.get_json()
    email = data.get('email')
    password = data.get('password')
    
    if not email or not password:
        return jsonify({'success': False, 'error': 'Email y contraseña requeridos'}), 400
    
    result = cognito.login_user(email, password)
    if result['success']:
        return jsonify({
            'success': True,
            'message': 'Login exitoso con Cognito',
            'token': result['token']
        }), 200
    return jsonify({'success': False, 'error': result.get('error')}), 401

# ============ ENDPOINTS CURSOS (PROTEGIDOS) ============
@app.route('/api/cursos', methods=['GET'])
def listar_cursos():
    conn = get_db()
    cur = conn.cursor(cursor_factory=RealDictCursor)
    cur.execute('''
        SELECT c.*, cat.nombre as categoria_nombre 
        FROM cursos c 
        LEFT JOIN categorias cat ON c.categoria_id = cat.id 
        ORDER BY c.created_at DESC
    ''')
    cursos = cur.fetchall()
    cur.close()
    conn.close()
    
    for c in cursos:
        if c.get('precio'):
            c['precio'] = float(c['precio'])
    
    return jsonify({'success': True, 'data': cursos, 'count': len(cursos)}), 200

@app.route('/api/cursos', methods=['POST'])
@token_required_cognito
def crear_curso():
    data = request.get_json()
    nombre = data.get('nombre')
    precio = data.get('precio')
    categoria_id = data.get('categoria_id')
    
    if not nombre or not precio:
        return jsonify({'success': False, 'error': 'Nombre y precio requeridos'}), 400
    
    conn = get_db()
    cur = conn.cursor()
    cur.execute('''
        INSERT INTO cursos (nombre, descripcion, precio, categoria_id, user_email)
        VALUES (%s, %s, %s, %s, %s) RETURNING id
    ''', (nombre, data.get('descripcion', ''), precio, categoria_id, g.current_user.get('email')))
    
    curso_id = cur.fetchone()[0]
    conn.commit()
    cur.close()
    conn.close()
    
    return jsonify({'success': True, 'message': 'Curso creado', 'id': curso_id}), 201

@app.route('/api/cursos/<int:id>', methods=['PUT'])
@token_required_cognito
def actualizar_curso(id):
    data = request.get_json()
    
    conn = get_db()
    cur = conn.cursor()
    cur.execute('''
        UPDATE cursos 
        SET nombre=%s, descripcion=%s, precio=%s, categoria_id=%s
        WHERE id=%s
    ''', (data.get('nombre'), data.get('descripcion'), data.get('precio'), data.get('categoria_id'), id))
    
    conn.commit()
    cur.close()
    conn.close()
    
    return jsonify({'success': True, 'message': 'Curso actualizado'}), 200

@app.route('/api/cursos/<int:id>', methods=['DELETE'])
@token_required_cognito
def eliminar_curso(id):
    conn = get_db()
    cur = conn.cursor()
    cur.execute("DELETE FROM cursos WHERE id=%s", (id,))
    conn.commit()
    cur.close()
    conn.close()
    
    return jsonify({'success': True, 'message': 'Curso eliminado'}), 200

# ============ ENDPOINTS CATEGORÍAS ============
@app.route('/api/categorias', methods=['GET'])
def listar_categorias():
    conn = get_db()
    cur = conn.cursor(cursor_factory=RealDictCursor)
    cur.execute("SELECT * FROM categorias ORDER BY nombre")
    categorias = cur.fetchall()
    cur.close()
    conn.close()
    
    return jsonify({'success': True, 'data': categorias}), 200

@app.route('/api/categorias', methods=['POST'])
@token_required_cognito
def crear_categoria():
    data = request.get_json()
    nombre = data.get('nombre')
    
    if not nombre:
        return jsonify({'success': False, 'error': 'Nombre requerido'}), 400
    
    conn = get_db()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO categorias (nombre, descripcion) VALUES (%s, %s) ON CONFLICT (nombre) DO NOTHING RETURNING id",
        (nombre, data.get('descripcion', ''))
    )
    result = cur.fetchone()
    conn.commit()
    cur.close()
    conn.close()
    
    if result:
        return jsonify({'success': True, 'message': 'Categoría creada', 'id': result[0]}), 201
    return jsonify({'success': False, 'error': 'La categoría ya existe'}), 400

# ============ FILTROS ============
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
    
    conn = get_db()
    cur = conn.cursor(cursor_factory=RealDictCursor)
    cur.execute(query, params)
    cursos = cur.fetchall()
    cur.close()
    conn.close()
    
    for c in cursos:
        if c.get('precio'):
            c['precio'] = float(c['precio'])
    
    return jsonify({'success': True, 'data': cursos, 'count': len(cursos)}), 200

# ============ HEALTH CHECK ============
@app.route('/health')
def health():
    return jsonify({
        'status': 'ok',
        'auth': 'AWS Cognito (simulado)',
        'version': '2.0',
        'mode': 'simulado'
    })

@app.route('/')
def home():
    return jsonify({
        'api': 'Gestión de Cursos v2.0',
        'auth': 'AWS Cognito',
        'endpoints': {
            'register': 'POST /api/cognito/register',
            'login': 'POST /api/cognito/login',
            'cursos': 'GET /api/cursos',
            'crear_curso': 'POST /api/cursos (token required)',
            'categorias': 'GET /api/categorias',
            'filtros': 'GET /api/cursos/filtros?categoria=1&fecha_inicio=2026-04-01&fecha_fin=2026-04-30'
        }
    })

if __name__ == '__main__':
    init_db()
    print("\n" + "="*60)
    print("🔐 API con AWS Cognito - FASE 2 COMPLETADA")
    print("="*60)
    print(f"📡 Modo: {'SIMULADO (local)' if USE_MOCK_COGNITO else 'AWS REAL'}")
    print(f"🌐 Servidor: http://localhost:{PORT}")
    print("\n📝 Endpoints disponibles:")
    print("   🔓 Públicos:")
    print("      POST /api/cognito/register - Registrar usuario")
    print("      POST /api/cognito/login    - Iniciar sesión")
    print("      GET  /api/cursos           - Listar cursos")
    print("      GET  /api/categorias       - Listar categorías")
    print("      GET  /api/cursos/filtros   - Filtrar cursos")
    print("\n   🔒 Protegidos (requieren token):")
    print("      POST /api/cursos           - Crear curso")
    print("      PUT  /api/cursos/<id>      - Actualizar curso")
    print("      DELETE /api/cursos/<id>    - Eliminar curso")
    print("      POST /api/categorias       - Crear categoría")
    print("="*60 + "\n")
    
    app.run(host='0.0.0.0', port=PORT, debug=True)

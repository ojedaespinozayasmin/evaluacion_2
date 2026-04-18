from flask import Flask, jsonify, request, g
from flask_cors import CORS
from app.services.cognito_service import CognitoService
from functools import wraps
import psycopg2
from psycopg2.extras import RealDictCursor
import os
from datetime import datetime

app = Flask(__name__)
CORS(app)

cognito = CognitoService()
PORT = 5001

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
        CREATE TABLE IF NOT EXISTS users (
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
    categorias = ['Programación', 'Diseño', 'Marketing', 'Data Science', 'IA']
    for cat in categorias:
        cur.execute("INSERT INTO categorias (nombre) SELECT %s WHERE NOT EXISTS (SELECT 1 FROM categorias WHERE nombre=%s)", (cat, cat))
    conn.commit()
    cur.close()
    conn.close()
    print("✅ Base de datos lista")

def token_required_cognito(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        token = request.headers.get('Authorization', '').replace('Bearer ', '')
        if not token:
            return jsonify({'success': False, 'error': 'Token requerido'}), 401
        
        result = cognito.verify_token(token)
        if not result['success']:
            return jsonify({'success': False, 'error': 'Token inválido'}), 401
        
        g.current_user = result['user']
        return f(*args, **kwargs)
    return decorated

# Endpoints Cognito
@app.route('/api/cognito/register', methods=['POST'])
def cognito_register():
    data = request.get_json()
    result = cognito.register_user(data.get('email'), data.get('password'), data.get('name'))
    if result['success']:
        return jsonify({'success': True, 'message': 'Registrado', 'token': result.get('token')}), 201
    return jsonify({'success': False, 'error': result.get('error')}), 400

@app.route('/api/cognito/login', methods=['POST'])
def cognito_login():
    data = request.get_json()
    result = cognito.login_user(data.get('email'), data.get('password'))
    if result['success']:
        return jsonify({'success': True, 'token': result['token']}), 200
    return jsonify({'success': False, 'error': result.get('error')}), 401

# Endpoints protegidos con Cognito
@app.route('/api/cursos', methods=['GET'])
def listar_cursos():
    conn = get_db()
    cur = conn.cursor(cursor_factory=RealDictCursor)
    cur.execute('SELECT c.*, cat.nombre as categoria FROM cursos c LEFT JOIN categorias cat ON c.categoria_id = cat.id ORDER BY c.created_at DESC')
    cursos = cur.fetchall()
    cur.close(); conn.close()
    for c in cursos:
        if c.get('precio'): c['precio'] = float(c['precio'])
    return jsonify({'success': True, 'data': cursos}), 200

@app.route('/api/cursos', methods=['POST'])
@token_required_cognito
def crear_curso():
    data = request.get_json()
    conn = get_db()
    cur = conn.cursor()
    cur.execute('''
        INSERT INTO cursos (nombre, descripcion, precio, categoria_id, user_email)
        VALUES (%s, %s, %s, %s, %s) RETURNING id
    ''', (data['nombre'], data.get('descripcion', ''), data['precio'], data.get('categoria_id'), g.current_user.get('email')))
    curso_id = cur.fetchone()[0]
    conn.commit()
    cur.close(); conn.close()
    return jsonify({'success': True, 'message': 'Curso creado', 'id': curso_id}), 201

@app.route('/api/categorias', methods=['GET'])
def listar_categorias():
    conn = get_db()
    cur = conn.cursor(cursor_factory=RealDictCursor)
    cur.execute("SELECT * FROM categorias")
    cats = cur.fetchall()
    cur.close(); conn.close()
    return jsonify({'success': True, 'data': cats}), 200

@app.route('/health')
def health():
    return jsonify({'status': 'ok', 'auth': 'Cognito Ready', 'mode': 'simulado' if cognito.use_mock else 'aws-real'})

if __name__ == '__main__':
    init_db()
    print("\n" + "="*50)
    print("🔐 API con AWS Cognito (Fase 2)")
    print(f"Modo: {'SIMULADO' if cognito.use_mock else 'AWS REAL'}")
    print(f"🌐 http://localhost:{PORT}")
    print("="*50)
    app.run(host='0.0.0.0', port=PORT, debug=True)

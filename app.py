from flask import Flask, jsonify
from flask_cors import CORS
from app.config.config import config
from app.models import db
from app.controllers.auth_controller import AuthController
from app.controllers.curso_controller import CursoController
from app.controllers.categoria_controller import CategoriaController
from app.middleware.auth_middleware import token_required
from flask_swagger_ui import get_swaggerui_blueprint
import os

def create_app(config_name=None):
    """Factory pattern para crear la aplicación"""
    if config_name is None:
        config_name = os.getenv('FLASK_ENV', 'development')
    
    app = Flask(__name__)
    app.config.from_object(config[config_name])
    
    # Inicializar extensiones
    CORS(app)
    db.init_app(app)
    
    # Configurar Swagger
    SWAGGER_URL = '/api/docs'
    API_URL = '/swagger.json'
    
    @app.route('/swagger.json')
    def swagger():
        return jsonify(get_swagger_spec())
    
    swagger_ui = get_swaggerui_blueprint(
        SWAGGER_URL,
        API_URL,
        config={'app_name': "Gestión de Cursos API"}
    )
    app.register_blueprint(swagger_ui, url_prefix=SWAGGER_URL)
    
    # Rutas públicas
    app.add_url_rule('/api/auth/register', view_func=AuthController.register, methods=['POST'])
    app.add_url_rule('/api/auth/login', view_func=AuthController.login, methods=['POST'])
    
    # Rutas protegidas
    app.add_url_rule('/api/auth/me', view_func=AuthController.me, methods=['GET'])
    app.add_url_rule('/api/cursos', view_func=CursoController.listar_cursos, methods=['GET'])
    app.add_url_rule('/api/cursos', view_func=token_required(CursoController.crear_curso), methods=['POST'])
    app.add_url_rule('/api/cursos/<int:id>', view_func=CursoController.obtener_curso, methods=['GET'])
    app.add_url_rule('/api/cursos/<int:id>', view_func=token_required(CursoController.actualizar_curso), methods=['PUT'])
    app.add_url_rule('/api/cursos/<int:id>', view_func=token_required(CursoController.eliminar_curso), methods=['DELETE'])
    
    # Rutas de categorías
    app.add_url_rule('/api/categorias', view_func=CategoriaController.listar_categorias, methods=['GET'])
    app.add_url_rule('/api/categorias', view_func=token_required(CategoriaController.crear_categoria), methods=['POST'])
    
    @app.route('/health')
    def health():
        return jsonify({'status': 'ok', 'message': 'API funcionando correctamente'})
    
    @app.route('/')
    def index():
        return jsonify({
            'message': 'API Gestión de Cursos v2.0',
            'version': '2.0.0',
            'documentation': '/api/docs',
            'endpoints': {
                'auth': '/api/auth/register, /api/auth/login',
                'cursos': '/api/cursos',
                'categorias': '/api/categorias'
            }
        })
    
    return app

def get_swagger_spec():
    """Especificación Swagger/OpenAPI"""
    return {
        "openapi": "3.0.0",
        "info": {
            "title": "API Gestión de Cursos v2",
            "description": "API con autenticación JWT",
            "version": "2.0.0"
        },
        "servers": [
            {"url": "http://localhost:5000", "description": "Local"},
            {"url": "https://api.gestion-cursos.com", "description": "Producción"}
        ],
        "components": {
            "securitySchemes": {
                "bearerAuth": {
                    "type": "http",
                    "scheme": "bearer",
                    "bearerFormat": "JWT"
                }
            }
        },
        "security": [{"bearerAuth": []}],
        "paths": {
            "/api/auth/register": {
                "post": {
                    "summary": "Registro de usuario",
                    "requestBody": {
                        "required": True,
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "object",
                                    "properties": {
                                        "email": {"type": "string"},
                                        "password": {"type": "string"},
                                        "name": {"type": "string"}
                                    },
                                    "required": ["email", "password"]
                                }
                            }
                        }
                    }
                }
            },
            "/api/auth/login": {
                "post": {
                    "summary": "Inicio de sesión",
                    "requestBody": {
                        "required": True,
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "object",
                                    "properties": {
                                        "email": {"type": "string"},
                                        "password": {"type": "string"}
                                    },
                                    "required": ["email", "password"]
                                }
                            }
                        }
                    }
                }
            },
            "/api/cursos": {
                "get": {"summary": "Listar cursos"},
                "post": {"summary": "Crear curso (requiere auth)"}
            }
        }
    }

# Crear aplicación
app = create_app(os.getenv('FLASK_ENV', 'development'))

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)

from functools import wraps
from flask import request, jsonify, g
from app.services.auth_service import AuthService
from app.models import User, db

def token_required(f):
    """Decorador para proteger endpoints con JWT"""
    @wraps(f)
    def decorated(*args, **kwargs):
        token = None
        
        # Obtener token del header
        auth_header = request.headers.get('Authorization')
        if auth_header and auth_header.startswith('Bearer '):
            token = auth_header.split(' ')[1]
        
        if not token:
            return jsonify({'success': False, 'error': 'Token requerido'}), 401
        
        # Verificar token
        payload = AuthService.verify_token(token)
        if not payload:
            return jsonify({'success': False, 'error': 'Token inválido o expirado'}), 401
        
        # Obtener usuario
        user = User.query.get(payload['user_id'])
        if not user:
            return jsonify({'success': False, 'error': 'Usuario no encontrado'}), 401
        
        g.current_user = user
        return f(*args, **kwargs)
    
    return decorated

def optional_token(f):
    """Decorador que permite token opcional"""
    @wraps(f)
    def decorated(*args, **kwargs):
        token = None
        
        auth_header = request.headers.get('Authorization')
        if auth_header and auth_header.startswith('Bearer '):
            token = auth_header.split(' ')[1]
            payload = AuthService.verify_token(token)
            if payload:
                user = User.query.get(payload['user_id'])
                if user:
                    g.current_user = user
        
        return f(*args, **kwargs)
    
    return decorated

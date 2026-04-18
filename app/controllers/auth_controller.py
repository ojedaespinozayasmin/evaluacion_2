from flask import request, jsonify, g
from app.services.cognito_service import CognitoService
import jwt
import os

cognito = CognitoService()
JWT_SECRET = os.getenv('JWT_SECRET_KEY', 's3cr3t0-k3y')

class AuthController:
    
    @staticmethod
    def register_cognito():
        """Registro usando AWS Cognito"""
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
                'message': 'Usuario registrado en Cognito',
                'user_sub': result.get('user_sub'),
                'token': result.get('token')
            }), 201
        return jsonify({'success': False, 'error': result.get('error')}), 400
    
    @staticmethod
    def login_cognito():
        """Login usando AWS Cognito"""
        data = request.get_json()
        email = data.get('email')
        password = data.get('password')
        
        result = cognito.login_user(email, password)
        if result['success']:
            return jsonify({
                'success': True,
                'message': 'Login exitoso con Cognito',
                'token': result['token']
            }), 200
        return jsonify({'success': False, 'error': result.get('error')}), 401
    
    @staticmethod
    def verify_cognito_token():
        """Verificar token de Cognito (middleware)"""
        token = request.headers.get('Authorization', '').replace('Bearer ', '')
        if not token:
            return jsonify({'success': False, 'error': 'Token requerido'}), 401
        
        result = cognito.verify_token(token)
        if result['success']:
            g.current_user = result['user']
            return None
        return jsonify({'success': False, 'error': 'Token inválido'}), 401

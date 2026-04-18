import jwt
import bcrypt
from datetime import datetime, timedelta
from flask import current_app
from app.models import User, db
import re

class AuthService:
    
    @staticmethod
    def hash_password(password):
        """Hash de contraseña con bcrypt"""
        salt = bcrypt.gensalt()
        return bcrypt.hashpw(password.encode('utf-8'), salt).decode('utf-8')
    
    @staticmethod
    def verify_password(password, password_hash):
        """Verificar contraseña"""
        return bcrypt.checkpw(password.encode('utf-8'), password_hash.encode('utf-8'))
    
    @staticmethod
    def generate_token(user_id, email):
        """Generar token JWT"""
        payload = {
            'user_id': user_id,
            'email': email,
            'exp': datetime.utcnow() + timedelta(seconds=current_app.config['JWT_ACCESS_TOKEN_EXPIRES']),
            'iat': datetime.utcnow()
        }
        return jwt.encode(payload, current_app.config['JWT_SECRET_KEY'], algorithm='HS256')
    
    @staticmethod
    def verify_token(token):
        """Verificar token JWT"""
        try:
            payload = jwt.decode(
                token, 
                current_app.config['JWT_SECRET_KEY'], 
                algorithms=['HS256']
            )
            return payload
        except jwt.ExpiredSignatureError:
            return None
        except jwt.InvalidTokenError:
            return None
    
    @staticmethod
    def validate_email(email):
        """Validar formato de email"""
        pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        return re.match(pattern, email) is not None
    
    @staticmethod
    def register_user(email, password, name=None):
        """Registrar nuevo usuario"""
        # Validaciones
        if not AuthService.validate_email(email):
            return {'success': False, 'error': 'Email inválido'}
        
        if len(password) < 6:
            return {'success': False, 'error': 'La contraseña debe tener al menos 6 caracteres'}
        
        # Verificar si el usuario ya existe
        existing_user = User.query.filter_by(email=email).first()
        if existing_user:
            return {'success': False, 'error': 'El email ya está registrado'}
        
        # Crear usuario
        user = User(
            email=email,
            password_hash=AuthService.hash_password(password),
            name=name
        )
        
        db.session.add(user)
        db.session.commit()
        
        # Generar token
        token = AuthService.generate_token(user.id, user.email)
        
        return {
            'success': True,
            'message': 'Usuario registrado exitosamente',
            'token': token,
            'user': {
                'id': user.id,
                'email': user.email,
                'name': user.name
            }
        }
    
    @staticmethod
    def login_user(email, password):
        """Iniciar sesión"""
        user = User.query.filter_by(email=email).first()
        
        if not user:
            return {'success': False, 'error': 'Credenciales inválidas'}
        
        if not AuthService.verify_password(password, user.password_hash):
            return {'success': False, 'error': 'Credenciales inválidas'}
        
        # Generar token
        token = AuthService.generate_token(user.id, user.email)
        
        return {
            'success': True,
            'message': 'Login exitoso',
            'token': token,
            'user': {
                'id': user.id,
                'email': user.email,
                'name': user.name
            }
        }

import os
import boto3
from jose import jwt
from datetime import datetime, timedelta

class CognitoService:
    def __init__(self):
        # Modo simulado si no hay credenciales AWS
        self.use_mock = not all([os.getenv('AWS_COGNITO_USER_POOL_ID'), os.getenv('AWS_COGNITO_CLIENT_ID')])
        
        if not self.use_mock:
            self.client = boto3.client('cognito-idp', region_name=os.getenv('AWS_REGION', 'us-east-1'))
            self.user_pool_id = os.getenv('AWS_COGNITO_USER_POOL_ID')
            self.client_id = os.getenv('AWS_COGNITO_CLIENT_ID')
            self.client_secret = os.getenv('AWS_COGNITO_CLIENT_SECRET')
        else:
            print("⚠️ Modo simulado: usando JWT local (sin AWS)")
    
    def register_user(self, email, password, name):
        """Registro de usuario en Cognito (o simulado)"""
        if self.use_mock:
            # Simulación: crear token JWT local
            token = jwt.encode({
                'sub': email,
                'email': email,
                'name': name,
                'exp': datetime.utcnow() + timedelta(days=1)
            }, 'mock-secret-key', algorithm='HS256')
            return {'success': True, 'user_sub': email, 'token': token}
        
        try:
            response = self.client.sign_up(
                ClientId=self.client_id,
                Username=email,
                Password=password,
                UserAttributes=[
                    {'Name': 'email', 'Value': email},
                    {'Name': 'name', 'Value': name}
                ]
            )
            return {'success': True, 'user_sub': response['UserSub']}
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    def login_user(self, email, password):
        """Login en Cognito (o simulado)"""
        if self.use_mock:
            token = jwt.encode({
                'sub': email,
                'email': email,
                'exp': datetime.utcnow() + timedelta(hours=1)
            }, 'mock-secret-key', algorithm='HS256')
            return {'success': True, 'token': token}
        
        try:
            response = self.client.initiate_auth(
                ClientId=self.client_id,
                AuthFlow='USER_PASSWORD_AUTH',
                AuthParameters={'USERNAME': email, 'PASSWORD': password}
            )
            return {'success': True, 'token': response['AuthenticationResult']['AccessToken']}
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    def verify_token(self, token):
        """Verificar token de Cognito (o simulado)"""
        if self.use_mock:
            try:
                payload = jwt.decode(token, 'mock-secret-key', algorithms=['HS256'])
                return {'success': True, 'user': payload}
            except:
                return {'success': False, 'error': 'Token inválido'}
        
        try:
            response = self.client.get_user(AccessToken=token)
            return {'success': True, 'user': response}
        except Exception as e:
            return {'success': False, 'error': str(e)}

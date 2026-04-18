#!/usr/bin/env python3
from app import create_app
from app.models import db, User, Categoria, Curso
from app.services.auth_service import AuthService

def init_database():
    """Inicializar la base de datos con datos de prueba"""
    app = create_app('development')
    
    with app.app_context():
        # Crear tablas
        db.drop_all()
        db.create_all()
        
        # Crear categorías
        categorias = [
            Categoria(nombre='Programación', descripcion='Cursos de programación'),
            Categoria(nombre='Diseño', descripcion='Cursos de diseño gráfico'),
            Categoria(nombre='Marketing', descripcion='Cursos de marketing digital'),
            Categoria(nombre='Data Science', descripcion='Cursos de ciencia de datos'),
            Categoria(nombre='Inteligencia Artificial', descripcion='Cursos de IA'),
        ]
        
        for cat in categorias:
            db.session.add(cat)
        
        db.session.commit()
        
        # Crear usuario admin
        admin = User(
            email='admin@cursos.com',
            password_hash=AuthService.hash_password('admin123'),
            name='Administrador'
        )
        db.session.add(admin)
        db.session.commit()
        
        # Crear cursos de ejemplo
        cursos = [
            Curso(
                nombre='Python Avanzado',
                descripcion='Curso completo de Python',
                precio=99.99,
                categoria_id=1,
                user_id=1
            ),
            Curso(
                nombre='Diseño UI/UX',
                descripcion='Diseño de interfaces modernas',
                precio=79.99,
                categoria_id=2,
                user_id=1
            ),
        ]
        
        for curso in cursos:
            db.session.add(curso)
        
        db.session.commit()
        
        print("✅ Base de datos inicializada correctamente")
        print(f"📊 Categorías: {len(categorias)}")
        print(f"👤 Usuario admin: admin@cursos.com / admin123")
        print(f"📚 Cursos: {len(cursos)}")

if __name__ == '__main__':
    init_database()

#!/bin/bash
echo "🚀 Iniciando API Gestión de Cursos v2.0"
echo "📦 Entorno: Desarrollo"
echo "🐘 Base de datos: PostgreSQL"

# Iniciar Docker Compose
docker-compose up -d db

# Esperar a que PostgreSQL esté listo
echo "Esperando a que la base de datos esté lista..."
sleep 5

# Inicializar base de datos
python3 init_db.py

# Iniciar aplicación
export FLASK_ENV=development
export DATABASE_URL=postgresql://postgres:postgres@localhost:5432/gestion_cursos_dev
python3 app.py

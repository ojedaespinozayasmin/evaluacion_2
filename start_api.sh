#!/bin/bash

# Activar entorno virtual
source venv/bin/activate

# Verificar PostgreSQL
if ! brew services list | grep -q "postgresql.*started"; then
    echo "Iniciando PostgreSQL..."
    brew services start postgresql@16
    sleep 2
fi

# Ejecutar API
echo "🚀 Iniciando API..."
python3 app_final_v2.py

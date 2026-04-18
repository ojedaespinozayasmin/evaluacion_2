FROM python:3.11-alpine

# Instalar dependencias del sistema
RUN apk add --no-cache \
    gcc \
    musl-dev \
    postgresql-dev \
    libffi-dev

WORKDIR /app

# Copiar requirements e instalar
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copiar aplicación
COPY app_fixed.py app.py
COPY templates/ templates/
COPY static/ static/

# Exponer puerto
EXPOSE 5000

# Comando para ejecutar
CMD ["python", "app.py"]

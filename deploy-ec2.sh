#!/bin/bash

# Configuración - CAMBIA ESTOS VALORES
EC2_IP="TU-IP-EC2"
SSH_KEY="~/.ssh/tu-key.pem"

echo "🚀 Desplegando en AWS EC2: $EC2_IP"

# Copiar archivos
scp -i $SSH_KEY -r . ec2-user@$EC2_IP:/home/ec2-user/gestion-cursos-api

# Conectar y ejecutar
ssh -i $SSH_KEY ec2-user@$EC2_IP << 'ENDSSH'
    cd /home/ec2-user/gestion-cursos-api
    
    # Instalar Docker
    sudo yum update -y
    sudo yum install docker -y
    sudo service docker start
    sudo usermod -a -G docker ec2-user
    
    # Construir imagen
    docker build -t gestion-cursos-api .
    
    # Detener contenedor anterior si existe
    docker stop gestion-cursos-api 2>/dev/null || true
    docker rm gestion-cursos-api 2>/dev/null || true
    
    # Ejecutar nuevo contenedor
    docker run -d \
        --name gestion-cursos-api \
        -p 80:5000 \
        --restart always \
        gestion-cursos-api
    
    echo "✅ API desplegada en http://$EC2_IP"
ENDSSH

echo "🎉 Despliegue completado"

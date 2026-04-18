# 🚀 Despliegue en AWS

## 1. Crear instancia EC2

```bash
# Lanzar instancia
- AMI: Amazon Linux 2023
- Tipo: t2.micro (free tier)
- Security Group: HTTP (80), SSH (22)

# Conectar
ssh -i key.pem ec2-user@tu-ip
```

## 2. Crear base de datos RDS

```bash
# PostgreSQL 16
- db.t3.micro
- 20GB almacenamiento
- Security Group: puerto 5432 (solo EC2)
```

## 3. URLs finales

- API: http://tu-ec2-ip
- Swagger: http://tu-ec2-ip/api/docs

#!/bin/bash

echo "=========================================="
echo "🧪 Probando API"
echo "=========================================="

# Test 1: Health check
echo -e "\n1. Health check:"
curl -s http://localhost:5001/health | python3 -m json.tool

# Test 2: Registrar usuario
echo -e "\n2. Registrar usuario:"
curl -s -X POST http://localhost:5001/api/auth/register \
  -H "Content-Type: application/json" \
  -d '{"email":"test_'$(date +%s)'@test.com","password":"123456","name":"Test"}' \
  | python3 -m json.tool

# Test 3: Listar categorías
echo -e "\n3. Listar categorías:"
curl -s http://localhost:5001/api/categorias | python3 -m json.tool

echo -e "\n=========================================="
echo "✅ Pruebas completadas"
echo "=========================================="

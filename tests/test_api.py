import requests
import json

BASE_URL = "http://localhost:5001"

def test_health():
    response = requests.get(f"{BASE_URL}/health")
    assert response.status_code == 200
    print("✅ Health check OK")

def test_categorias():
    response = requests.get(f"{BASE_URL}/api/categorias")
    assert response.status_code == 200
    data = response.json()
    assert data['success'] == True
    print(f"✅ Categorías: {len(data['data'])} encontradas")

def test_register():
    data = {
        "email": "test@gitlab.com",
        "password": "123456",
        "nombre": "GitLab Test"
    }
    response = requests.post(f"{BASE_URL}/api/register", json=data)
    assert response.status_code in [200, 201]
    print("✅ Registro OK")

def test_login():
    data = {
        "email": "test@gitlab.com",
        "password": "123456"
    }
    response = requests.post(f"{BASE_URL}/api/login", json=data)
    assert response.status_code == 200
    assert 'token' in response.json()
    print("✅ Login OK")

if __name__ == "__main__":
    print("="*50)
    print("🧪 Ejecutando pruebas CI/CD")
    print("="*50)
    test_health()
    test_categorias()
    test_register()
    test_login()
    print("="*50)
    print("✅ Todas las pruebas pasaron")
    print("="*50)

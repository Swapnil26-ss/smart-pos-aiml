from fastapi.testclient import TestClient
from api.main import app

# TestClient FastAPI la server chalu na karta test karayla madat karto
client = TestClient(app)

def test_health_check():
    response = client.get("/")
    assert response.status_code == 200
    assert response.json() == {"status": "Smart POS AI Backend is Running!"}

def test_get_products():
    response = client.get("/products")
    assert response.status_code == 200
    assert len(response.json()) > 0  # Kamit kami 1 product asayla hava

def test_get_segments():
    response = client.get("/ai/segments")
    assert response.status_code == 200
    assert len(response.json()) > 0
    
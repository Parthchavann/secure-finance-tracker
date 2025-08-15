import pytest
from fastapi.testclient import TestClient


def test_get_categories(client: TestClient, auth_headers, test_category):
    """Test getting categories list."""
    response = client.get("/api/categories/", headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    # Should include system categories created during user registration
    assert len(data) > 0


def test_create_category(client: TestClient, auth_headers):
    """Test creating a category."""
    response = client.post(
        "/api/categories/",
        json={
            "name": "New Category",
            "description": "A test category",
            "color": "#FF5733",
            "icon": "🆕",
            "category_type": "expense"
        },
        headers=auth_headers
    )
    assert response.status_code == 200
    data = response.json()
    assert data["name"] == "New Category"
    assert data["color"] == "#FF5733"
    assert data["category_type"] == "expense"


def test_create_duplicate_category(client: TestClient, auth_headers, test_category):
    """Test creating a duplicate category."""
    response = client.post(
        "/api/categories/",
        json={
            "name": test_category.name,
            "category_type": test_category.category_type
        },
        headers=auth_headers
    )
    assert response.status_code == 400
    assert "already exists" in response.json()["detail"]


def test_get_category_by_id(client: TestClient, auth_headers, test_category):
    """Test getting a specific category."""
    response = client.get(f"/api/categories/{test_category.id}", headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == test_category.id
    assert data["name"] == test_category.name


def test_update_category(client: TestClient, auth_headers, test_category):
    """Test updating a category."""
    response = client.put(
        f"/api/categories/{test_category.id}",
        json={
            "name": "Updated Category",
            "description": "Updated description"
        },
        headers=auth_headers
    )
    assert response.status_code == 200
    data = response.json()
    assert data["name"] == "Updated Category"
    assert data["description"] == "Updated description"


def test_delete_category_with_transactions(client: TestClient, auth_headers, test_category):
    """Test deleting a category that has transactions."""
    # Create a transaction first
    client.post(
        "/api/transactions/",
        json={
            "amount": "50.00",
            "description": "Test transaction",
            "transaction_date": "2024-01-15T10:00:00",
            "transaction_type": "expense",
            "category_id": test_category.id
        },
        headers=auth_headers
    )
    
    # Try to delete the category
    response = client.delete(f"/api/categories/{test_category.id}", headers=auth_headers)
    assert response.status_code == 400
    assert "transactions" in response.json()["detail"]


def test_filter_categories_by_type(client: TestClient, auth_headers):
    """Test filtering categories by type."""
    response = client.get(
        "/api/categories/?category_type=expense",
        headers=auth_headers
    )
    assert response.status_code == 200
    data = response.json()
    for category in data:
        assert category["category_type"] == "expense"


def test_get_category_not_found(client: TestClient, auth_headers):
    """Test getting a non-existent category."""
    response = client.get("/api/categories/99999", headers=auth_headers)
    assert response.status_code == 404


def test_unauthorized_category_access(client: TestClient):
    """Test unauthorized access to categories."""
    response = client.get("/api/categories/")
    assert response.status_code == 401
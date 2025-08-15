import pytest
from fastapi.testclient import TestClient
from decimal import Decimal


def test_create_transaction(client: TestClient, auth_headers, test_category, test_transaction_data):
    """Test creating a transaction."""
    test_transaction_data["category_id"] = test_category.id
    
    response = client.post(
        "/api/transactions/",
        json=test_transaction_data,
        headers=auth_headers
    )
    assert response.status_code == 200
    data = response.json()
    assert data["amount"] == "100.50"
    assert data["description"] == "Test transaction"
    assert data["category"]["name"] == test_category.name


def test_create_transaction_invalid_category(client: TestClient, auth_headers, test_transaction_data):
    """Test creating transaction with invalid category."""
    test_transaction_data["category_id"] = 99999
    
    response = client.post(
        "/api/transactions/",
        json=test_transaction_data,
        headers=auth_headers
    )
    assert response.status_code == 400


def test_get_transactions(client: TestClient, auth_headers):
    """Test getting transactions list."""
    response = client.get("/api/transactions/", headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)


def test_get_transactions_with_filters(client: TestClient, auth_headers, test_category):
    """Test getting transactions with filters."""
    # Create a transaction first
    client.post(
        "/api/transactions/",
        json={
            "amount": "50.00",
            "description": "Filtered transaction",
            "transaction_date": "2024-01-15T10:00:00",
            "transaction_type": "expense",
            "category_id": test_category.id
        },
        headers=auth_headers
    )
    
    # Test category filter
    response = client.get(
        f"/api/transactions/?category_id={test_category.id}",
        headers=auth_headers
    )
    assert response.status_code == 200
    data = response.json()
    for transaction in data:
        assert transaction["category"]["id"] == test_category.id


def test_get_transaction_by_id(client: TestClient, auth_headers, test_category):
    """Test getting a specific transaction."""
    # Create a transaction
    create_response = client.post(
        "/api/transactions/",
        json={
            "amount": "75.25",
            "description": "Specific transaction",
            "transaction_date": "2024-01-15T10:00:00",
            "transaction_type": "expense",
            "category_id": test_category.id
        },
        headers=auth_headers
    )
    transaction_id = create_response.json()["id"]
    
    # Get the transaction
    response = client.get(f"/api/transactions/{transaction_id}", headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == transaction_id
    assert data["description"] == "Specific transaction"


def test_update_transaction(client: TestClient, auth_headers, test_category):
    """Test updating a transaction."""
    # Create a transaction
    create_response = client.post(
        "/api/transactions/",
        json={
            "amount": "100.00",
            "description": "Original description",
            "transaction_date": "2024-01-15T10:00:00",
            "transaction_type": "expense",
            "category_id": test_category.id
        },
        headers=auth_headers
    )
    transaction_id = create_response.json()["id"]
    
    # Update the transaction
    response = client.put(
        f"/api/transactions/{transaction_id}",
        json={
            "description": "Updated description",
            "amount": "150.00"
        },
        headers=auth_headers
    )
    assert response.status_code == 200
    data = response.json()
    assert data["description"] == "Updated description"
    assert data["amount"] == "150.00"


def test_delete_transaction(client: TestClient, auth_headers, test_category):
    """Test deleting a transaction."""
    # Create a transaction
    create_response = client.post(
        "/api/transactions/",
        json={
            "amount": "25.50",
            "description": "To be deleted",
            "transaction_date": "2024-01-15T10:00:00",
            "transaction_type": "expense",
            "category_id": test_category.id
        },
        headers=auth_headers
    )
    transaction_id = create_response.json()["id"]
    
    # Delete the transaction
    response = client.delete(f"/api/transactions/{transaction_id}", headers=auth_headers)
    assert response.status_code == 200
    
    # Verify it's deleted
    get_response = client.get(f"/api/transactions/{transaction_id}", headers=auth_headers)
    assert get_response.status_code == 404


def test_get_monthly_summary(client: TestClient, auth_headers):
    """Test getting monthly summary."""
    response = client.get(
        "/api/transactions/summary/monthly?year=2024&month=1",
        headers=auth_headers
    )
    assert response.status_code == 200
    data = response.json()
    assert "period" in data
    assert "total_income" in data
    assert "total_expenses" in data


def test_unauthorized_access(client: TestClient):
    """Test unauthorized access to transactions."""
    response = client.get("/api/transactions/")
    assert response.status_code == 401
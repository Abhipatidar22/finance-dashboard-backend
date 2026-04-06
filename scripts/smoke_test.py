from datetime import date
from pathlib import Path
import sys

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from fastapi.testclient import TestClient

from app.main import app

def run():
    with TestClient(app) as client:
        health = client.get("/health")
        assert health.status_code == 200, health.text

        login = client.post(
            "/api/v1/auth/login",
            json={"email": "admin@example.com", "password": "Admin@123"},
        )
        assert login.status_code == 200, login.text
        token = login.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        create_user = client.post(
            "/api/v1/users",
            json={
                "name": "Data Analyst",
                "email": "analyst@example.com",
                "password": "Analyst@123",
                "role": "analyst",
            },
            headers=headers,
        )
        assert create_user.status_code in (201, 400), create_user.text

        users = client.get("/api/v1/users", headers=headers)
        assert users.status_code == 200, users.text
        analyst_id = next((u["id"] for u in users.json() if u["email"] == "analyst@example.com"), None)
        assert analyst_id, "analyst user missing"

        tx = client.post(
            "/api/v1/transactions",
            json={
                "amount": "1000.50",
                "type": "income",
                "category": "salary",
                "date": str(date.today()),
                "description": "Monthly salary",
                "user_id": analyst_id,
            },
            headers=headers,
        )
        assert tx.status_code == 201, tx.text

        tx_list = client.get("/api/v1/transactions?page=1&page_size=5", headers=headers)
        assert tx_list.status_code == 200, tx_list.text

        analytics = client.get("/api/v1/analytics/summary", headers=headers)
        assert analytics.status_code == 200, analytics.text

    print("Smoke test passed")


if __name__ == "__main__":
    run()

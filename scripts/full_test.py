from __future__ import annotations

import sys
import uuid
from datetime import date, timedelta
from pathlib import Path

from fastapi.testclient import TestClient

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from app.main import app  # noqa: E402


def assert_status(resp, expected: int):
    assert resp.status_code == expected, f"{resp.status_code} != {expected}: {resp.text}"


def login(client: TestClient, email: str, password: str) -> str:
    resp = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert_status(resp, 200)
    return resp.json()["access_token"]


def auth_headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def run():
    with TestClient(app) as client:
        run_id = uuid.uuid4().hex[:10]

        viewer_email = f"viewer_{run_id}@example.com"
        analyst_email = f"analyst_{run_id}@example.com"
        admin2_email = f"admin2_{run_id}@example.com"

        # Health
        assert_status(client.get("/health"), 200)

        # Admin login
        admin_token = login(client, "admin@example.com", "Admin@123")
        admin_h = auth_headers(admin_token)

        # Create 3 users: viewer, analyst, another admin
        viewer = client.post(
            "/api/v1/users",
            headers=admin_h,
            json={
                "name": "Viewer User",
                "email": viewer_email,
                "password": "Viewer@123",
                "role": "viewer",
            },
        )
        assert_status(viewer, 201)

        analyst = client.post(
            "/api/v1/users",
            headers=admin_h,
            json={
                "name": "Analyst User",
                "email": analyst_email,
                "password": "Analyst@123",
                "role": "analyst",
            },
        )
        assert_status(analyst, 201)

        admin2 = client.post(
            "/api/v1/users",
            headers=admin_h,
            json={
                "name": "Admin Two",
                "email": admin2_email,
                "password": "Admin2@123",
                "role": "admin",
            },
        )
        assert_status(admin2, 201)

        # List users as admin
        users_resp = client.get("/api/v1/users", headers=admin_h)
        assert_status(users_resp, 200)
        users = users_resp.json()
        viewer_id = next(u["id"] for u in users if u["email"] == viewer_email)
        analyst_id = next(u["id"] for u in users if u["email"] == analyst_email)

        # Login as viewer and analyst
        viewer_token = login(client, viewer_email, "Viewer@123")
        analyst_token = login(client, analyst_email, "Analyst@123")
        viewer_h = auth_headers(viewer_token)
        analyst_h = auth_headers(analyst_token)

        # RBAC: viewer/analyst cannot manage users
        assert_status(client.get("/api/v1/users", headers=viewer_h), 403)
        assert_status(client.get("/api/v1/users", headers=analyst_h), 403)

        # RBAC: analytics forbidden for viewer, allowed for analyst
        assert_status(client.get("/api/v1/analytics/totals", headers=viewer_h), 403)
        assert_status(client.get("/api/v1/analytics/totals", headers=analyst_h), 200)

        # RBAC: viewer/analyst cannot create transactions
        tx_try = client.post(
            "/api/v1/transactions",
            headers=viewer_h,
            json={
                "amount": "10.00",
                "type": "income",
                "category": "test",
                "date": str(date.today()),
                "description": "should fail",
                "user_id": viewer_id,
            },
        )
        assert_status(tx_try, 403)

        tx_try2 = client.post(
            "/api/v1/transactions",
            headers=analyst_h,
            json={
                "amount": "10.00",
                "type": "income",
                "category": "test",
                "date": str(date.today()),
                "description": "should fail",
                "user_id": analyst_id,
            },
        )
        assert_status(tx_try2, 403)

        # Admin creates transactions for analyst (mix categories/types/dates)
        today = date.today()
        tx_payloads = [
            {"amount": "1000.00", "type": "income", "category": "salary", "date": str(today), "description": "Salary", "user_id": analyst_id},
            {"amount": "50.25", "type": "expense", "category": "food", "date": str(today - timedelta(days=1)), "description": "Lunch", "user_id": analyst_id},
            {"amount": "70.00", "type": "expense", "category": "transport", "date": str(today - timedelta(days=32)), "description": "Metro", "user_id": analyst_id},
            {"amount": "200.00", "type": "income", "category": "freelance", "date": str(today - timedelta(days=40)), "description": "Gig", "user_id": analyst_id},
        ]

        created_ids: list[int] = []
        for p in tx_payloads:
            r = client.post("/api/v1/transactions", headers=admin_h, json=p)
            assert_status(r, 201)
            created_ids.append(r.json()["id"])

        # Validation: negative amount should fail
        bad = client.post(
            "/api/v1/transactions",
            headers=admin_h,
            json={
                "amount": "-1.00",
                "type": "income",
                "category": "bad",
                "date": str(today),
                "description": "bad",
                "user_id": analyst_id,
            },
        )
        assert bad.status_code in (422, 400), bad.text

        # List transactions (viewer can read)
        all_tx = client.get("/api/v1/transactions?page=1&page_size=2", headers=viewer_h)
        assert_status(all_tx, 200)
        assert all_tx.json()["pagination"]["page_size"] == 2
        assert len(all_tx.json()["items"]) <= 2

        # Filtering by type
        inc = client.get("/api/v1/transactions?type=income", headers=viewer_h)
        assert_status(inc, 200)
        assert all(item["type"] == "income" for item in inc.json()["items"])

        # Filtering by category (case-insensitive)
        food = client.get("/api/v1/transactions?category=FOOD", headers=viewer_h)
        assert_status(food, 200)
        assert all(item["category"].lower() == "food" for item in food.json()["items"])

        # Search
        s = client.get("/api/v1/transactions?search=Salary", headers=viewer_h)
        assert_status(s, 200)
        assert any("salary" in (item["description"] or "").lower() for item in s.json()["items"]) or any(
            "salary" in item["category"].lower() for item in s.json()["items"]
        )

        # Date range invalid
        dr = client.get(
            f"/api/v1/transactions?start_date={today}&end_date={today - timedelta(days=1)}",
            headers=viewer_h,
        )
        assert_status(dr, 400)

        # Update and delete (admin)
        update = client.put(
            f"/api/v1/transactions/{created_ids[0]}",
            headers=admin_h,
            json={"description": "Updated salary"},
        )
        assert_status(update, 200)
        assert update.json()["description"] == "Updated salary"

        delete = client.delete(f"/api/v1/transactions/{created_ids[1]}", headers=admin_h)
        assert_status(delete, 200)

        # Ensure deleted tx not visible
        after = client.get("/api/v1/transactions", headers=viewer_h)
        assert_status(after, 200)
        remaining_ids = {item["id"] for item in after.json()["items"]}
        assert created_ids[1] not in remaining_ids

        # Analytics (analyst)
        totals = client.get("/api/v1/analytics/totals", headers=analyst_h)
        assert_status(totals, 200)
        summary = client.get("/api/v1/analytics/summary", headers=analyst_h)
        assert_status(summary, 200)
        assert "totals" in summary.json()
        assert "category_wise_totals" in summary.json()
        assert "monthly_trends" in summary.json()
        assert len(summary.json()["recent_transaction_ids"]) <= 5

        # Deactivate viewer, then login should fail
        deact = client.patch(
            f"/api/v1/users/{viewer_id}/active",
            headers=admin_h,
            json={"is_active": False},
        )
        assert_status(deact, 200)
        resp = client.post(
            "/api/v1/auth/login",
            json={"email": viewer_email, "password": "Viewer@123"},
        )
        assert_status(resp, 401)

    print("Full integration test passed")


if __name__ == "__main__":
    run()

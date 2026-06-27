"""Backend tests for TechnoDonate messages API."""
import os
import time
import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL", "https://cinema-donate-queue.preview.emergentagent.com").rstrip("/")
API = f"{BASE_URL}/api"


@pytest.fixture(scope="module")
def client():
    s = requests.Session()
    s.headers.update({"Content-Type": "application/json"})
    return s


@pytest.fixture(autouse=True)
def cleanup(client):
    # purge before each test for isolation
    client.delete(f"{API}/messages")
    yield
    client.delete(f"{API}/messages")


class TestHealth:
    def test_root(self, client):
        r = client.get(f"{API}/")
        assert r.status_code == 200
        assert "TechnoDonate" in r.json().get("message", "")


class TestMessages:
    def test_create_returns_id_and_timestamp(self, client):
        r = client.post(f"{API}/messages", json={"nickname": "TEST_user", "message": "hello cosmos"})
        assert r.status_code == 200, r.text
        data = r.json()
        assert "id" in data and isinstance(data["id"], str) and len(data["id"]) > 0
        assert "timestamp" in data and isinstance(data["timestamp"], str)
        assert data["nickname"] == "TEST_user"
        assert data["message"] == "hello cosmos"

    def test_create_persists_via_get(self, client):
        client.post(f"{API}/messages", json={"nickname": "TEST_a", "message": "first"})
        time.sleep(0.05)
        client.post(f"{API}/messages", json={"nickname": "TEST_b", "message": "second"})
        time.sleep(0.05)
        client.post(f"{API}/messages", json={"nickname": "TEST_c", "message": "third"})

        r = client.get(f"{API}/messages")
        assert r.status_code == 200
        msgs = r.json()
        assert len(msgs) == 3
        # ascending order by timestamp
        timestamps = [m["timestamp"] for m in msgs]
        assert timestamps == sorted(timestamps)
        assert msgs[0]["nickname"] == "TEST_a"
        assert msgs[2]["nickname"] == "TEST_c"

    def test_count_total_and_today(self, client):
        for i in range(3):
            client.post(f"{API}/messages", json={"nickname": f"TEST_{i}", "message": "x"})
        r = client.get(f"{API}/messages/count")
        assert r.status_code == 200
        data = r.json()
        assert data["total"] == 3
        assert isinstance(data["today"], int)
        assert data["today"] >= 3

    def test_delete_all_clears(self, client):
        client.post(f"{API}/messages", json={"nickname": "TEST_x", "message": "to delete"})
        r = client.delete(f"{API}/messages")
        assert r.status_code == 200
        assert "deleted" in r.json()
        # verify empty
        r2 = client.get(f"{API}/messages")
        assert r2.status_code == 200
        assert r2.json() == []

    def test_reject_empty_nickname(self, client):
        r = client.post(f"{API}/messages", json={"nickname": "", "message": "hi"})
        assert r.status_code == 422

    def test_reject_empty_message(self, client):
        r = client.post(f"{API}/messages", json={"nickname": "ok", "message": ""})
        assert r.status_code == 422

    def test_reject_nickname_too_long(self, client):
        r = client.post(f"{API}/messages", json={"nickname": "a" * 31, "message": "hi"})
        assert r.status_code == 422

    def test_reject_message_too_long(self, client):
        r = client.post(f"{API}/messages", json={"nickname": "ok", "message": "m" * 201})
        assert r.status_code == 422

    def test_accept_boundary_lengths(self, client):
        r = client.post(f"{API}/messages", json={"nickname": "a" * 30, "message": "m" * 200})
        assert r.status_code == 200

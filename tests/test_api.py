import pytest
from fastapi.testclient import TestClient

from api.main import create_app
from api.seed import main as seed_main, seed

NEW = {"customer_name": "Ana", "customer_email": "ana@example.com", "subject": "Help"}


@pytest.fixture
def db_path(tmp_path):
    return str(tmp_path / "test.db")


@pytest.fixture
def client(db_path):
    return TestClient(create_app(db_path))


def test_create_then_read(client):
    created = client.post("/tickets", json=NEW)
    assert created.status_code == 201
    assert created.json()["status"] == "open"
    assert client.get(f"/tickets/{created.json()['id']}").json() == created.json()


def test_list_joins_customers_and_filters(db_path, client):
    seed("data/tickets.json", db_path)
    open_tickets = client.get("/tickets", params={"status": "open"}).json()
    assert [t["id"] for t in open_tickets] == [1, 2, 4]
    assert open_tickets[0]["customer_name"] == "Ana Silva"


def test_same_email_reuses_customer(client, db_path):
    client.post("/tickets", json=NEW)
    second = client.post("/tickets", json={**NEW, "customer_email": "ANA@example.com"})
    assert second.json()["customer_email"] == "ana@example.com"


def test_update(client):
    client.post("/tickets", json=NEW)
    response = client.patch("/tickets/1", json={"status": "closed", "priority": "high"})
    assert response.status_code == 200
    assert (response.json()["status"], response.json()["priority"]) == ("closed", "high")


def test_closed_ticket_must_be_reopened(client):
    client.post("/tickets", json=NEW)
    client.patch("/tickets/1", json={"status": "closed"})
    assert client.patch("/tickets/1", json={"priority": "low"}).status_code == 409
    assert client.patch("/tickets/1", json={"status": "open", "priority": "low"}).status_code == 200


@pytest.mark.parametrize(
    "payload",
    [{}, {**NEW, "subject": "   "}, {**NEW, "customer_email": "nope"},
     {**NEW, "priority": "urgent"}, {**NEW, "admin": True}],
)
def test_invalid_create(client, payload):
    assert client.post("/tickets", json=payload).status_code == 422


@pytest.mark.parametrize("payload", [{}, {"status": None}, {"subject": "x"}])
def test_invalid_update(client, payload):
    client.post("/tickets", json=NEW)
    assert client.patch("/tickets/1", json=payload).status_code == 422


def test_missing_records(client):
    assert client.get("/tickets/999").status_code == 404
    assert client.patch("/tickets/999", json={"status": "open"}).status_code == 404
    assert client.get(f"/tickets/{2**70}").status_code == 422


def test_data_survives_restart(db_path):
    TestClient(create_app(db_path)).post("/tickets", json=NEW)
    restarted = TestClient(create_app(db_path))
    assert restarted.get("/tickets/1").json()["subject"] == "Help"


def test_seeding_twice_fails_cleanly(db_path, monkeypatch, capsys):
    monkeypatch.setenv("TICKETS_DB", db_path)
    assert seed_main(["data/tickets.json"]) == 0
    assert seed_main(["data/tickets.json"]) == 1
    assert "already in the database" in capsys.readouterr().err

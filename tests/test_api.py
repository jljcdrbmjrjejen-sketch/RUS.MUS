# -*- coding: utf-8 -*-
"""Тесты API: коды ответов, обработка данных, расчёт стоимости."""
import re

MONEY = re.compile(r"^\d{1,3}( \d{3})*,\d{2} ₽$")
PHONE = re.compile(r"^\+7 \(\d{3}\) \d{3}-\d{2}-\d{2}$")


def test_health(client):
    r = client.get("/api/v1/health")
    assert r.status_code == 200
    body = r.json()
    assert body["data"]["status"] == "Работает"
    assert body["data"]["database"] == "Подключена"
    assert body["meta"]["request_id"]


def test_customers_are_processed(client):
    r = client.get("/api/v1/customers")
    assert r.status_code == 200
    items = r.json()["data"]
    assert len(items) == 6
    for c in items:
        assert '"' not in c["name"]
        if c["phone"]:
            assert PHONE.match(c["phone"])
        if c["inn"]:
            assert "*" in c["inn"]
        assert isinstance(c["roles"], list)


def test_customer_card(client):
    r = client.get("/api/v1/customers/000000001")
    assert r.status_code == 200
    data = r.json()["data"]
    assert data["name"] == "ООО «Поставка»"
    assert data["phone"] == "+7 (919) 863-45-92"
    assert data["inn"] is None
    assert data["roles"] == ["Покупатель", "Поставщик"]


def test_customer_not_found_envelope(client):
    r = client.get("/api/v1/customers/999999999")
    assert r.status_code == 404
    error = r.json()["error"]
    assert error["code"] == "NOT_FOUND"
    assert "999999999" in error["message"]


def test_products_money_format(client):
    r = client.get("/api/v1/products")
    assert r.status_code == 200
    items = r.json()["data"]
    assert len(items) == 6
    for p in items:
        assert MONEY.match(p["sale_price"])


def test_product_cost_by_specification(client):
    r = client.get("/api/v1/products/5/cost")
    assert r.status_code == 200
    data = r.json()["data"]
    assert data["product_name"] == "Сметана классическая 15% 540г."
    assert data["materials_cost"] == "36,70 ₽"
    assert data["unit_cost"] == "36,70 ₽"
    assert data["cost_source"] == "Спецификация"


def test_order_totals(client):
    r = client.get("/api/v1/orders")
    assert r.status_code == 200
    order = r.json()["data"][0]
    assert order["order_number"] == "№ 2 от 06.06.2025"
    assert order["sale_total"] == "2 488,00 ₽"
    assert order["production_cost_total"] == "2 398,00 ₽"
    assert order["margin"] == "90,00 ₽"


def test_order_details(client):
    r = client.get("/api/v1/orders/1")
    assert r.status_code == 200
    data = r.json()["data"]
    assert len(data["items"]) == 3
    assert data["customer"]["name"] == "ООО «Ассоль»"
    assert data["totals"]["sale_total"] == "2 488,00 ₽"
    line = data["items"][2]
    assert line["product_name"] == "Молоко 2,5% 900г."
    assert line["sale_amount"] == "790,00 ₽"
    assert line["production_cost"] == "700,00 ₽"


def test_order_full_cost_query(client):
    r = client.get("/api/v1/orders/1/cost")
    assert r.status_code == 200
    data = r.json()["data"]
    assert len(data["items"]) == 3
    assert data["totals"]["sale_total"] == "2 488,00 ₽"
    assert data["totals"]["production_cost_total"] == "2 398,00 ₽"
    assert data["totals"]["margin_total"] == "90,00 ₽"


def test_production_card(client):
    r = client.get("/api/v1/production/1")
    assert r.status_code == 200
    data = r.json()["data"]
    assert data["product_name"] == "Сметана классическая 15% 540г."
    assert len(data["materials"]) == 2
    names = {m["name"] for m in data["materials"]}
    assert names == {"Молоко нормализованное", "Закваска сметанная"}


def test_create_order(client):
    payload = {
        "customer_id": "000000010",
        "order_date": "2025-06-10",
        "items": [{"product_id": 1, "qty": 2}],
    }
    r = client.post("/api/v1/orders", json=payload)
    assert r.status_code == 201
    data = r.json()["data"]
    order_id = data["order_id"]
    assert data["order_date"] == "10.06.2025"
    assert data["items"][0]["sale_price"] == "80,00 ₽"
    assert data["items"][0]["sale_amount"] == "160,00 ₽"

    detail = client.get(f"/api/v1/orders/{order_id}")
    assert detail.status_code == 200
    assert detail.json()["data"]["totals"]["sale_total"] == "160,00 ₽"


def test_create_order_unknown_customer(client):
    r = client.post("/api/v1/orders", json={
        "customer_id": "999999999",
        "items": [{"product_id": 1, "qty": 1}],
    })
    assert r.status_code == 422
    assert r.json()["error"]["code"] == "VALIDATION_ERROR"


def test_create_order_validation_error(client):
    r = client.post("/api/v1/orders", json={"customer_id": "000000010", "items": []})
    assert r.status_code == 422
    error = r.json()["error"]
    assert error["code"] == "VALIDATION_ERROR"
    assert error["details"]


def test_customers_pagination_and_filter(client):
    r = client.get("/api/v1/customers", params={"role": "buyer", "page_size": 2})
    assert r.status_code == 200
    body = r.json()
    assert len(body["data"]) == 2
    assert body["meta"]["count"] == 4  # покупателей в исходном JSON четверо
    assert all("Покупатель" in c["roles"] for c in body["data"])

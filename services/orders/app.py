"""Сервис заказов: спрашивает цену у catalog и шлёт событие в Redis."""

import json
import os
import time

import redis
import requests
from flask import Flask, jsonify, redirect, render_template, request, url_for

app = Flask(__name__)

CATALOG_URL = os.getenv("CATALOG_URL", "http://localhost:5001")
NOTIFIER_URL = os.getenv("NOTIFIER_URL", "http://localhost:5003")
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
QUEUE = "order_events"

orders_db = []
next_id = 1


def get_redis():
    return redis.from_url(REDIS_URL, decode_responses=True)


def fetch_products():
    try:
        resp = requests.get(f"{CATALOG_URL}/products", timeout=5)
        if resp.status_code == 200:
            return resp.json()
    except requests.RequestException:
        pass
    return []


def fetch_notifications():
    try:
        resp = requests.get(f"{NOTIFIER_URL}/notifications", timeout=5)
        if resp.status_code == 200:
            return resp.json()
    except requests.RequestException:
        pass
    return []


def make_order(customer: str, sku: str, quantity: int):
    global next_id

    resp = requests.get(f"{CATALOG_URL}/products/{sku}", timeout=5)
    if resp.status_code != 200:
        raise ValueError("товар не найден в catalog")

    product = resp.json()
    total = product["price"] * quantity

    order = {
        "id": next_id,
        "customer": customer,
        "product": sku,
        "product_name": product["name"],
        "quantity": quantity,
        "total": total,
    }
    next_id += 1
    orders_db.append(order)

    event = {
        "type": "order_created",
        "order_id": order["id"],
        "customer": customer,
        "product": product["name"],
        "total": total,
    }
    get_redis().lpush(QUEUE, json.dumps(event, ensure_ascii=False))
    return order


@app.get("/")
def index():
    # чуть ждём, чтобы notifier успел обработать Redis
    time.sleep(0.3)
    return render_template(
        "index.html",
        products=fetch_products(),
        orders=list(reversed(orders_db)),
        notifications=list(reversed(fetch_notifications())),
        message=request.args.get("message"),
        error=request.args.get("error"),
    )


@app.post("/create")
def create_from_form():
    customer = (request.form.get("customer") or "").strip()
    sku = (request.form.get("product") or "").strip()
    try:
        quantity = int(request.form.get("quantity") or 1)
    except ValueError:
        return redirect(url_for("index", error="неверное количество"))

    if not customer or not sku or quantity < 1:
        return redirect(url_for("index", error="заполните все поля"))

    try:
        order = make_order(customer, sku, quantity)
    except Exception as exc:  # noqa: BLE001
        return redirect(url_for("index", error=str(exc)))

    return redirect(url_for("index", message=f"Заказ #{order['id']} создан"))


@app.get("/health")
def health():
    return jsonify({"status": "ok", "service": "orders"})


@app.get("/orders")
def list_orders():
    return jsonify(orders_db)


@app.post("/orders")
def create_order():
    data = request.get_json(silent=True) or {}
    customer = (data.get("customer") or "").strip()
    sku = (data.get("product") or "").strip()
    quantity = int(data.get("quantity") or 1)

    if not customer or not sku:
        return jsonify({"error": "нужны customer и product"}), 400
    if quantity < 1:
        return jsonify({"error": "quantity должно быть >= 1"}), 400

    try:
        order = make_order(customer, sku, quantity)
    except requests.RequestException as exc:
        return jsonify({"error": f"catalog недоступен: {exc}"}), 502
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 404

    return jsonify(order), 201


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", "5002")))

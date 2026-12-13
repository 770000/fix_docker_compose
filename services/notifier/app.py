"""Сервис уведомлений: читает очередь Redis и сохраняет сообщения."""

import json
import os
import threading
import time

import redis
from flask import Flask, jsonify

app = Flask(__name__)

REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
QUEUE = "order_events"

# Список уведомлений в памяти
notifications = []


def get_redis():
    return redis.from_url(REDIS_URL, decode_responses=True)


def worker():
    """Фоновый цикл: ждёт сообщения из Redis и сохраняет их."""
    r = get_redis()
    print("Notifier worker запущен, жду события…")
    while True:
        try:
            item = r.brpop(QUEUE, timeout=2)
            if not item:
                continue
            _, raw = item
            event = json.loads(raw)
            message = (
                f"Заказ #{event['order_id']}: {event['customer']} купил "
                f"{event['product']} на {event['total']} ₽"
            )
            note = {
                "order_id": event["order_id"],
                "message": message,
            }
            notifications.append(note)
            print("Новое уведомление:", message)
        except Exception as exc:  # noqa: BLE001
            print("Ошибка worker:", exc)
            time.sleep(1)


@app.get("/")
def index():
    return jsonify(
        {
            "service": "notifier",
            "endpoints": ["/notifications", "/health"],
        }
    )


@app.get("/health")
def health():
    return jsonify({"status": "ok", "service": "notifier"})


@app.get("/notifications")
def list_notifications():
    return jsonify(notifications)


# Стартуем worker вместе с приложением
threading.Thread(target=worker, daemon=True).start()


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", "5003")))

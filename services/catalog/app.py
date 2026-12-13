"""Сервис каталога: отдаёт список товаров."""

from flask import Flask, jsonify

app = Flask(__name__)

PRODUCTS = {
    "notebook": {"name": "Ноутбук", "price": 89990},
    "keyboard": {"name": "Клавиатура", "price": 7490},
    "mouse": {"name": "Мышь", "price": 2990},
}


@app.get("/")
def index():
    return jsonify(
        {
            "service": "catalog",
            "endpoints": ["/products", "/products/<sku>", "/health"],
        }
    )


@app.get("/health")
def health():
    return jsonify({"status": "ok", "service": "catalog"})


@app.get("/products")
def list_products():
    items = [
        {"sku": sku, **info}
        for sku, info in PRODUCTS.items()
    ]
    return jsonify(items)


@app.get("/products/<sku>")
def get_product(sku):
    product = PRODUCTS.get(sku)
    if not product:
        return jsonify({"error": "товар не найден"}), 404
    return jsonify({"sku": sku, **product})


if __name__ == "__main__":
    import os

    app.run(host="0.0.0.0", port=int(os.getenv("PORT", "5001")))

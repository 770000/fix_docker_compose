# 3 Flask-сервиса + Redis

`orders` спрашивает цену у `catalog` по HTTP и шлёт событие в Redis.  
`notifier` читает Redis и сохраняет уведомление.

## Запуск

```bash
docker compose up --build
```

Откройте в браузере: **http://localhost:5002/**

Там форма заказа, список заказов и уведомлений.

## curl (по желанию)

```bash
curl http://localhost:5001/products

curl -X POST http://localhost:5002/orders -H "Content-Type: application/json" -d "{\"customer\":\"Анна\",\"product\":\"keyboard\",\"quantity\":2}"

curl http://localhost:5003/notifications
```

Товары: `notebook`, `keyboard`, `mouse`.

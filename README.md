# 🤖 Telegram Store Order Bot

A modular, production-ready e-commerce order bot built with **Python**, **`python-telegram-bot`**, and **SQLite**. Features a full shopping cart, product images, promo codes, customer order tracking, and an in-chat **Admin Panel** with live order status notifications.

## ✨ Features

* **SQLite Database (`database.py`):** Reliable local persistence for products, orders, and promo codes—auto-seeded on first run.
* **Product Photos & Inline Catalog:** Browse products with images, descriptions, and clean inline navigation.
* **Interactive Shopping Cart:** Per-user cart with `➕`, `➖`, and `❌` controls for individual items.
* **Validated Checkout + Promo Codes:** Step-by-step checkout with phone validation and discount codes (`SAVE10`, `WELCOME20`).
* **Customer Order History (`My Orders`):** Users can check their recent orders and live statuses.
* **In-Chat Admin Panel (`/admin`):**
  * Add new products (including uploading photos directly in Telegram)
  * Delete existing products
  * View store statistics (total orders, pending orders, revenue)
  * Update order status (`Confirmed` → `Shipped` → `Delivered`) with **automatic customer notifications**
* **Clean Architecture:** Organized into separate modules (`bot.py`, `database.py`, `handlers/user.py`, `handlers/admin.py`) with proper logging and `.env` configuration.

## 📁 Project Structure

```text
telegram-store-order-bot/
├── bot.py              # Entry point & handler registration
├── database.py         # SQLite database wrapper & seed data
├── handlers/
│   ├── __init__.py
│   ├── user.py         # Storefront, cart, checkout & promo codes
│   └── admin.py        # Admin panel, product CRUD & order status updates
├── .env.example        # Environment variable template
├── requirements.txt
└── README.md

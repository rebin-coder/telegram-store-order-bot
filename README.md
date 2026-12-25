# 🤖 Telegram Store Order Bot

An interactive, lightweight e-commerce order bot built with **Python** and **`python-telegram-bot`**. It allows customers to browse products, manage a shopping cart, submit checkout details, and automatically forwards formatted orders to the store admin while logging every order locally in `orders.json`.

## ✨ Features

* **Interactive Inline Menus:** Smooth button-based navigation for browsing products, viewing details, and managing the cart.
* **Shopping Cart System:** Per-user cart management with quantity tracking, subtotal calculation, and cart clearing.
* **Step-by-Step Checkout Flow:** Guided conversation collecting the customer's full name, phone number, and delivery address.
* **Admin Notifications:** Automatically sends a formatted order summary to the configured `ADMIN_CHAT_ID`.
* **Local JSON Logging:** Saves every order with a unique Order ID and timestamp to `orders.json`.

## 🚀 Quick Start

1. **Clone the repository:**
   ```bash
   git clone [https://github.com/rebin-coder/telegram-store-order-bot.git](https://github.com/rebin-coder/telegram-store-order-bot.git)
   cd telegram-store-order-bot

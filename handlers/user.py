import re
import json
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes, ConversationHandler

from database import Database

# Checkout conversation states
NAME, PHONE, ADDRESS, PROMO = range(4)

STATUS_EMOJI = {
    "Pending": "⏳",
    "Confirmed": "✅",
    "Shipped": "🚚",
    "Delivered": "🎉",
    "Cancelled": "❌",
}


def main_menu_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🛍️ Browse Products", callback_data="browse")],
        [
            InlineKeyboardButton("🛒 View Cart", callback_data="view_cart"),
            InlineKeyboardButton("📦 My Orders", callback_data="my_orders"),
        ],
        [InlineKeyboardButton("ℹ️ About Store", callback_data="about")],
    ])


def _get_db(context: ContextTypes.DEFAULT_TYPE) -> Database:
    return context.bot_data["db"]


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    text = (
        "👋 *Welcome to our Store Bot!*\n\n"
        "Browse our catalog, manage your cart, track orders, and apply promo codes."
    )
    if update.message:
        await update.message.reply_text(text, parse_mode="Markdown", reply_markup=main_menu_keyboard())
    elif update.callback_query:
        query = update.callback_query
        await query.answer()
        if query.message.photo:
            await query.message.delete()
            await context.bot.send_message(
                chat_id=query.message.chat_id,
                text=text,
                parse_mode="Markdown",
                reply_markup=main_menu_keyboard(),
            )
        else:
            await query.edit_message_text(text, parse_mode="Markdown", reply_markup=main_menu_keyboard())


async def user_button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()
    data = query.data
    db = _get_db(context)

    cart: dict = context.user_data.setdefault("cart", {})

    if data == "home":
        await start(update, context)

    elif data == "browse":
        products = db.get_products()
        if not products:
            await query.edit_message_text(
                "🛍️ No products available right now.",
                reply_markup=main_menu_keyboard(),
            )
            return

        keyboard = [
            [InlineKeyboardButton(f"{p['name']} — ${p['price']:.2f}", callback_data=f"item_{p['id']}")]
            for p in products
        ]
        keyboard.append([InlineKeyboardButton("⬅️ Back", callback_data="home")])

        if query.message.photo:
            await query.message.delete()
            await context.bot.send_message(
                chat_id=query.message.chat_id,
                text="🛍️ *Select a product to view details:*",
                parse_mode="Markdown",
                reply_markup=InlineKeyboardMarkup(keyboard),
            )
        else:
            await query.edit_message_text(
                "🛍️ *Select a product to view details:*",
                parse_mode="Markdown",
                reply_markup=InlineKeyboardMarkup(keyboard),
            )

    elif data.startswith("item_"):
        pid = int(data.replace("item_", ""))
        product = db.get_product(pid)
        if not product:
            await query.edit_message_text("❌ Product not found.", reply_markup=main_menu_keyboard())
            return

        caption = (
            f"*{product['name']}*\n"
            f"💵 Price: *${product['price']:.2f}*\n\n"
            f"📝 {product['description'] or 'No description provided.'}"
        )
        keyboard = InlineKeyboardMarkup([
            [InlineKeyboardButton("➕ Add to Cart", callback_data=f"add_{pid}")],
            [InlineKeyboardButton("🛒 View Cart", callback_data="view_cart")],
            [InlineKeyboardButton("⬅️ Back to Products", callback_data="browse")],
        ])

        if product["photo"]:
            await query.message.delete()
            await context.bot.send_photo(
                chat_id=query.message.chat_id,
                photo=product["photo"],
                caption=caption,
                parse_mode="Markdown",
                reply_markup=keyboard,
            )
        else:
            await query.edit_message_text(caption, parse_mode="Markdown", reply_markup=keyboard)

    elif data.startswith("add_"):
        pid = str(int(data.replace("add_", "")))
        cart[pid] = cart.get(pid, 0) + 1
        product = db.get_product(int(pid))
        name = product["name"] if product else "Item"
        await query.answer(f"✅ Added {name} to cart (x{cart[pid]})", show_alert=False)

    elif data.startswith("cart_inc_"):
        pid = data.replace("cart_inc_", "")
        cart[pid] = cart.get(pid, 0) + 1
        await _render_cart(query, context, db)

    elif data.startswith("cart_dec_"):
        pid = data.replace("cart_dec_", "")
        if pid in cart:
            cart[pid] -= 1
            if cart[pid] <= 0:
                del cart[pid]
        await _render_cart(query, context, db)

    elif data.startswith("cart_rem_"):
        pid = data.replace("cart_rem_", "")
        cart.pop(pid, None)
        await _render_cart(query, context, db)

    elif data == "view_cart":
        await _render_cart(query, context, db)

    elif data == "clear_cart":
        context.user_data["cart"] = {}
        await query.edit_message_text("🗑️ Your cart has been cleared.", reply_markup=main_menu_keyboard())

    elif data == "my_orders":
        orders = db.get_user_orders(update.effective_user.id)
        if not orders:
            await query.edit_message_text(
                "📦 You haven't placed any orders yet.",
                reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🛍️ Browse Products", callback_data="browse")], [InlineKeyboardButton("⬅️ Back", callback_data="home")]]),
            )
            return

        lines = ["📦 *Your Recent Orders:*\n"]
        for o in orders:
            emoji = STATUS_EMOJI.get(o["status"], "📦")
            lines.append(
                f"{emoji} `{o['order_code']}` — *${o['total']:.2f}*\n"
                f"   Status: *{o['status']}* | {o['created_at']}"
            )
        await query.edit_message_text(
            "\n".join(lines),
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("⬅️ Back", callback_data="home")]]),
        )

    elif data == "about":
        about_text = (
            "ℹ️ *About This Store*\n\n"
            "• Powered by Python, SQLite & `python-telegram-bot`.\n"
            "• Try promo code `SAVE10` at checkout for 10% off!\n"
            "• Live order status updates sent directly here."
        )
        await query.edit_message_text(
            about_text,
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("⬅️ Back", callback_data="home")]]),
        )


async def _render_cart(query, context: ContextTypes.DEFAULT_TYPE, db: Database) -> None:
    cart: dict = context.user_data.get("cart", {})
    if not cart:
        text = "🛒 Your cart is currently empty."
        keyboard = InlineKeyboardMarkup([
            [InlineKeyboardButton("🛍️ Browse Products", callback_data="browse")],
            [InlineKeyboardButton("⬅️ Back", callback_data="home")],
        ])
    else:
        total = 0.0
        lines = ["🛒 *Your Shopping Cart:*\n"]
        rows = []
        for pid_str, qty in list(cart.items()):
            product = db.get_product(int(pid_str))
            if not product:
                del cart[pid_str]
                continue
            subtotal = product["price"] * qty
            total += subtotal
            lines.append(f"• *{product['name']}* x{qty} = ${subtotal:.2f}")
            rows.append([
                InlineKeyboardButton("➖", callback_data=f"cart_dec_{pid_str}"),
                InlineKeyboardButton(f"{product['name'][:14]} ({qty})", callback_data="noop"),
                InlineKeyboardButton("➕", callback_data=f"cart_inc_{pid_str}"),
                InlineKeyboardButton("❌", callback_data=f"cart_rem_{pid_str}"),
            ])

        lines.append(f"\n💰 *Subtotal: ${total:.2f}*")
        rows.append([InlineKeyboardButton("✅ Proceed to Checkout", callback_data="checkout")])
        rows.append([
            InlineKeyboardButton("🗑️ Clear Cart", callback_data="clear_cart"),
            InlineKeyboardButton("⬅️ Back", callback_data="home"),
        ])
        text = "\n".join(lines)
        keyboard = InlineKeyboardMarkup(rows)

    if query.message.photo:
        await query.message.delete()
        await context.bot.send_message(
            chat_id=query.message.chat_id,
            text=text,
            parse_mode="Markdown",
            reply_markup=keyboard,
        )
    else:
        await query.edit_message_text(text, parse_mode="Markdown", reply_markup=keyboard)


# ==========================================
# CHECKOUT CONVERSATION
# ==========================================
async def start_checkout(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    if not context.user_data.get("cart"):
        await query.edit_message_text("🛒 Your cart is empty!", reply_markup=main_menu_keyboard())
        return ConversationHandler.END
    await query.edit_message_text("📝 *Step 1/4:* Please enter your **full name**:\n\n_(Send /cancel to abort)_", parse_mode="Markdown")
    return NAME


async def get_name(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    name = update.message.text.strip()
    if len(name) < 2:
        await update.message.reply_text("⚠️ Please enter a valid full name:")
        return NAME
    context.user_data["name"] = name
    await update.message.reply_text("📞 *Step 2/4:* Please enter your **phone number**:", parse_mode="Markdown")
    return PHONE


async def get_phone(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    phone = update.message.text.strip()
    digits = re.sub(r"\D", "", phone)
    if len(digits) < 7 or len(digits) > 15:
        await update.message.reply_text("⚠️ Invalid phone number. Please enter 7–15 digits:")
        return PHONE
    context.user_data["phone"] = phone
    await update.message.reply_text("📍 *Step 3/4:* Please enter your **delivery address**:", parse_mode="Markdown")
    return ADDRESS


async def get_address(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    context.user_data["address"] = update.message.text.strip()
    await update.message.reply_text(
        "🎟️ *Step 4/4:* Have a promo code? Enter it now (e.g. `SAVE10`) or type `skip`:",
        parse_mode="Markdown",
    )
    return PROMO


async def get_promo_and_finish(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    db = _get_db(context)
    admin_id = context.bot_data.get("admin_id")
    raw_code = update.message.text.strip()

    promo_code = None
    percent = 0
    if raw_code.lower() != "skip":
        percent = db.get_promo_discount(raw_code)
        if percent > 0:
            promo_code = raw_code.upper()
        else:
            await update.message.reply_text("ℹ️ Promo code not found; continuing without discount.")

    cart: dict = context.user_data.get("cart", {})
    items = []
    subtotal = 0.0
    for pid_str, qty in cart.items():
        product = db.get_product(int(pid_str))
        if not product:
            continue
        item_sub = product["price"] * qty
        subtotal += item_sub
        items.append({"name": product["name"], "qty": qty, "subtotal": round(item_sub, 2)})

    discount = round(subtotal * (percent / 100.0), 2)
    total = round(subtotal - discount, 2)

    order_code = db.create_order(
        user_id=update.effective_user.id,
        username=update.effective_user.username or "N/A",
        customer_name=context.user_data["name"],
        phone=context.user_data["phone"],
        address=context.user_data["address"],
        items=items,
        subtotal=round(subtotal, 2),
        discount=discount,
        promo_code=promo_code,
        total=total,
    )

    # Notify admin
    if admin_id:
        items_summary = "\n".join([f"  • {i['name']} x{i['qty']} (${i['subtotal']:.2f})" for i in items])
        promo_line = f"\n🎟️ Promo: `{promo_code}` (-${discount:.2f})" if promo_code else ""
        admin_msg = (
            f"🚨 *NEW ORDER RECEIVED*\n\n"
            f"🆔 `{order_code}`\n"
            f"👤 {context.user_data['name']} (@{update.effective_user.username or 'N/A'})\n"
            f"📞 {context.user_data['phone']}\n"
            f"📍 {context.user_data['address']}\n\n"
            f"🛍️ *Items:*\n{items_summary}{promo_line}\n\n"
            f"💰 *Total: ${total:.2f}*"
        )
        admin_kb = InlineKeyboardMarkup([[
            InlineKeyboardButton("✅ Confirm", callback_data=f"adm_st_{order_code}_Confirmed"),
            InlineKeyboardButton("🚚 Ship", callback_data=f"adm_st_{order_code}_Shipped"),
        ]])
        try:
            await context.bot.send_message(chat_id=admin_id, text=admin_msg, parse_mode="Markdown", reply_markup=admin_kb)
        except Exception as exc:
            context.bot_data["logger"].error("Failed to notify admin: %s", exc)

    context.user_data["cart"] = {}
    discount_text = f"\n🎟️ Discount ({promo_code}): -${discount:.2f}" if promo_code else ""
    await update.message.reply_text(
        f"✅ *Order Confirmed!*\n\n"
        f"🆔 Order ID: `{order_code}`\n"
        f"💵 Subtotal: ${subtotal:.2f}{discount_text}\n"
        f"💰 *Final Total: ${total:.2f}*\n\n"
        f"We will notify you here as your order status updates!",
        parse_mode="Markdown",
        reply_markup=main_menu_keyboard(),
    )
    return ConversationHandler.END


async def cancel_checkout(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    await update.message.reply_text("❌ Checkout cancelled.", reply_markup=main_menu_keyboard())
    return ConversationHandler.END

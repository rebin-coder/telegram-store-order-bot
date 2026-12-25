from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes, ConversationHandler

from database import Database

# Add-product states
P_NAME, P_PRICE, P_DESC, P_PHOTO = range(4)


def _is_admin(update: Update, context: ContextTypes.DEFAULT_TYPE) -> bool:
    admin_id = context.bot_data.get("admin_id")
    return bool(admin_id and str(update.effective_user.id) == str(admin_id))


def admin_menu_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("➕ Add Product", callback_data="adm_add_prod")],
        [InlineKeyboardButton("🗑️ Delete Product", callback_data="adm_del_list")],
        [InlineKeyboardButton("📋 Recent Orders", callback_data="adm_orders")],
        [InlineKeyboardButton("📊 Store Stats", callback_data="adm_stats")],
    ])


async def admin_panel(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not _is_admin(update, context):
        if update.message:
            await update.message.reply_text("⛔ Unauthorized.")
        return
    text = "🛠️ *Admin Panel*\nChoose an action:"
    if update.message:
        await update.message.reply_text(text, parse_mode="Markdown", reply_markup=admin_menu_kb())
    elif update.callback_query:
        await update.callback_query.edit_message_text(text, parse_mode="Markdown", reply_markup=admin_menu_kb())


async def admin_button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()
    if not _is_admin(update, context):
        await query.answer("⛔ Unauthorized", show_alert=True)
        return

    db: Database = context.bot_data["db"]
    data = query.data

    if data == "adm_home":
        await admin_panel(update, context)

    elif data == "adm_stats":
        stats = db.get_stats()
        text = (
            "📊 *Store Statistics*\n\n"
            f"• Total Orders: *{stats['total_orders']}*\n"
            f"• Pending Orders: *{stats['pending_orders']}*\n"
            f"• Total Revenue: *${stats['total_revenue']:.2f}*"
        )
        await query.edit_message_text(
            text,
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("⬅️ Back", callback_data="adm_home")]]),
        )

    elif data == "adm_del_list":
        products = db.get_products()
        if not products:
            await query.edit_message_text(
                "No products to delete.",
                reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("⬅️ Back", callback_data="adm_home")]]),
            )
            return
        kb = [[InlineKeyboardButton(f"❌ {p['name']} (${p['price']:.2f})", callback_data=f"adm_del_{p['id']}")] for p in products]
        kb.append([InlineKeyboardButton("⬅️ Back", callback_data="adm_home")])
        await query.edit_message_text("Select a product to delete:", reply_markup=InlineKeyboardMarkup(kb))

    elif data.startswith("adm_del_"):
        pid = int(data.replace("adm_del_", ""))
        db.delete_product(pid)
        await query.edit_message_text("✅ Product deleted.", reply_markup=admin_menu_kb())

    elif data == "adm_orders":
        orders = db.get_recent_orders(5)
        if not orders:
            await query.edit_message_text(
                "No orders yet.",
                reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("⬅️ Back", callback_data="adm_home")]]),
            )
            return
        for o in orders:
            text = (
                f"🆔 `{o['order_code']}` | *{o['status']}*\n"
                f"👤 {o['customer_name']} | 📞 {o['phone']}\n"
                f"💰 *${o['total']:.2f}* | {o['created_at']}"
            )
            kb = InlineKeyboardMarkup([[
                InlineKeyboardButton("✅ Confirm", callback_data=f"adm_st_{o['order_code']}_Confirmed"),
                InlineKeyboardButton("🚚 Ship", callback_data=f"adm_st_{o['order_code']}_Shipped"),
                InlineKeyboardButton("🎉 Deliver", callback_data=f"adm_st_{o['order_code']}_Delivered"),
            ]])
            await context.bot.send_message(chat_id=update.effective_chat.id, text=text, parse_mode="Markdown", reply_markup=kb)

    elif data.startswith("adm_st_"):
        _, _, order_code, new_status = data.split("_", 3)
        order = db.update_order_status(order_code, new_status)
        if not order:
            await query.answer("Order not found", show_alert=True)
            return
        await query.edit_message_text(
            f"✅ Order `{order_code}` updated to *{new_status}*.",
            parse_mode="Markdown",
        )
        # Notify customer automatically
        try:
            await context.bot.send_message(
                chat_id=order["user_id"],
                text=f"📦 *Order Update*\n\nYour order `{order_code}` is now *{new_status}*!",
                parse_mode="Markdown",
            )
        except Exception as exc:
            context.bot_data["logger"].warning("Could not notify customer %s: %s", order["user_id"], exc)


# ==========================================
# ADD PRODUCT CONVERSATION
# ==========================================
async def start_add_product(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    if not _is_admin(update, context):
        return ConversationHandler.END
    await query.edit_message_text("➕ Enter the **product name**:\n_(Send /cancel to abort)_", parse_mode="Markdown")
    return P_NAME


async def add_p_name(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    context.user_data["p_name"] = update.message.text.strip()
    await update.message.reply_text("💵 Enter the **price** (number only, e.g. `29.99`):", parse_mode="Markdown")
    return P_PRICE


async def add_p_price(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    try:
        price = float(update.message.text.strip())
        if price <= 0:
            raise ValueError
    except ValueError:
        await update.message.reply_text("⚠️ Please enter a valid positive number:")
        return P_PRICE
    context.user_data["p_price"] = price
    await update.message.reply_text("📝 Enter a short **description**:", parse_mode="Markdown")
    return P_DESC


async def add_p_desc(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    context.user_data["p_desc"] = update.message.text.strip()
    await update.message.reply_text("🖼️ Send a **product photo**, paste an image URL, or type `skip`:", parse_mode="Markdown")
    return P_PHOTO


async def add_p_photo(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    photo = None
    if update.message.photo:
        photo = update.message.photo[-1].file_id
    elif update.message.text and update.message.text.strip().lower() != "skip":
        photo = update.message.text.strip()

    db: Database = context.bot_data["db"]
    pid = db.add_product(
        name=context.user_data["p_name"],
        price=context.user_data["p_price"],
        description=context.user_data["p_desc"],
        photo=photo,
    )
    await update.message.reply_text(
        f"✅ Product added! (ID: `{pid}`)",
        parse_mode="Markdown",
        reply_markup=admin_menu_kb(),
    )
    return ConversationHandler.END


async def cancel_admin(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    await update.message.reply_text("❌ Cancelled.", reply_markup=admin_menu_kb())
    return ConversationHandler.END

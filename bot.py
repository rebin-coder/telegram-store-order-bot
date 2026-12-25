import logging
import os
from dotenv import load_dotenv
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    MessageHandler,
    ConversationHandler,
    filters,
)

from database import Database
from handlers.user import (
    start,
    user_button_handler,
    start_checkout,
    get_name,
    get_phone,
    get_address,
    get_promo_and_finish,
    cancel_checkout,
    NAME,
    PHONE,
    ADDRESS,
    PROMO,
)
from handlers.admin import (
    admin_panel,
    admin_button_handler,
    start_add_product,
    add_p_name,
    add_p_price,
    add_p_desc,
    add_p_photo,
    cancel_admin,
    P_NAME,
    P_PRICE,
    P_DESC,
    P_PHOTO,
)

load_dotenv()

logging.basicConfig(
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger("store-bot")


def main() -> None:
    bot_token = os.getenv("BOT_TOKEN")
    admin_id = os.getenv("ADMIN_CHAT_ID")
    db_path = os.getenv("DB_PATH", "store.db")

    if not bot_token:
        raise RuntimeError("BOT_TOKEN is missing! Set it in your .env file or environment variables.")

    db = Database(db_path=db_path)

    app = Application.builder().token(bot_token).build()
    app.bot_data["db"] = db
    app.bot_data["admin_id"] = admin_id
    app.bot_data["logger"] = logger

    checkout_conv = ConversationHandler(
        entry_points=[CallbackQueryHandler(start_checkout, pattern="^checkout$")],
        states={
            NAME: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_name)],
            PHONE: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_phone)],
            ADDRESS: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_address)],
            PROMO: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_promo_and_finish)],
        },
        fallbacks=[CommandHandler("cancel", cancel_checkout)],
    )

    add_product_conv = ConversationHandler(
        entry_points=[CallbackQueryHandler(start_add_product, pattern="^adm_add_prod$")],
        states={
            P_NAME: [MessageHandler(filters.TEXT & ~filters.COMMAND, add_p_name)],
            P_PRICE: [MessageHandler(filters.TEXT & ~filters.COMMAND, add_p_price)],
            P_DESC: [MessageHandler(filters.TEXT & ~filters.COMMAND, add_p_desc)],
            P_PHOTO: [MessageHandler((filters.TEXT | filters.PHOTO) & ~filters.COMMAND, add_p_photo)],
        },
        fallbacks=[CommandHandler("cancel", cancel_admin)],
    )

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("admin", admin_panel))
    app.add_handler(checkout_conv)
    app.add_handler(add_product_conv)
    app.add_handler(CallbackQueryHandler(admin_button_handler, pattern="^adm_"))
    app.add_handler(CallbackQueryHandler(user_button_handler))

    logger.info("Store Order Bot started successfully.")
    app.run_polling()


if __name__ == "__main__":
    main()

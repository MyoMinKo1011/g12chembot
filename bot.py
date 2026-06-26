import asyncio
import logging
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    MessageHandler,
    ConversationHandler,
    filters,
)
from config import BOT_TOKEN
from database.schema import init_db
from handlers import TOPIC, MODE, QUIZ, RESULT
from handlers.menu import (
    start_command,
    menu_command,
    handle_menu_callbacks,
    help_command,
)
from handlers.topics import show_topics, select_topic
from handlers.mode import select_mode
from handlers.quiz import (
    handle_callback_answer,
    handle_text_answer,
    handle_result_action,
    reload_command,
    load_questions,
)
from handlers.score import score_command
from handlers.leaderboard import leaderboard_command

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)


async def main():
    if not BOT_TOKEN:
        logger.error("BOT_TOKEN not set. Copy .env.example to .env and add your token.")
        return

    init_db()
    load_questions()

    app = Application.builder().token(BOT_TOKEN).build()

    # Standalone commands (work outside quiz conversation)
    app.add_handler(CommandHandler("menu", menu_command))
    app.add_handler(CommandHandler("score", score_command))
    app.add_handler(CommandHandler("leaderboard", leaderboard_command))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(CommandHandler("reload", reload_command))
    app.add_handler(
        CallbackQueryHandler(
            handle_menu_callbacks, pattern="^(my_score|show_leaderboard|show_help)$"
        )
    )

    # Quiz conversation — /start enters directly into topic selection
    quiz_conv = ConversationHandler(
        entry_points=[
            CommandHandler("start", start_command),
            CallbackQueryHandler(show_topics, pattern="^start_quiz$"),
        ],
        states={
            TOPIC: [CallbackQueryHandler(select_topic, pattern="^topic:")],
            MODE: [CallbackQueryHandler(select_mode, pattern="^mode:")],
            QUIZ: [
                CallbackQueryHandler(handle_callback_answer, pattern="^answer:"),
                MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text_answer),
            ],
            RESULT: [
                CallbackQueryHandler(
                    handle_result_action, pattern="^(play_again|back_menu|show_help)$"
                )
            ],
        },
        fallbacks=[
            CommandHandler("cancel", menu_command),
            CommandHandler("start", start_command),
            CommandHandler("score", score_command),
            CommandHandler("leaderboard", leaderboard_command),
            CommandHandler("help", help_command),
            CommandHandler("reload", reload_command),
            CommandHandler("menu", menu_command),
            CallbackQueryHandler(show_topics, pattern="^start_quiz$"),
        ],
        name="quiz_conversation",
        persistent=False,
        per_message=False,
        per_user=True,
    )
    app.add_handler(quiz_conv)

    await app.initialize()
    await app.start()
    logger.info("Bot started. Polling...")
    await app.updater.start_polling(allowed_updates=["message", "callback_query"])
    await asyncio.Event().wait()


if __name__ == "__main__":
    asyncio.run(main())

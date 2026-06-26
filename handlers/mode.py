from telegram import Update
from telegram.ext import ContextTypes, ConversationHandler
from handlers import QUIZ
from handlers.quiz import start_quiz


async def select_mode(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    mode = query.data.split(":", 1)[1]
    context.user_data["selected_mode"] = mode

    result = await start_quiz(update, context)
    if result is None:
        return ConversationHandler.END

    return QUIZ

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes, ConversationHandler
from handlers.score import build_score_text
from handlers.leaderboard import build_leaderboard_text
from handlers import TOPIC

HELP_TEXT = (
    "ℹ️ အသုံးပြုနိုင်သော Command များ\n\n"
    "/start \\- Quiz စတင်ရန်\n"
    "/menu \\- ပင်မ Menu ပြရန်\n"
    "/score \\- ကိုယ်ပိုင်ရမှတ်ကြည့်ရန်\n"
    "/leaderboard \\- ရမှတ်စာရင်းကြည့်ရန်\n"
    "/help \\- အကူအညီပြရန်\n\n"
    "Quiz ကစားနည်း\n"
    "၁\\. \"/start\" သို့မဟုတ် \"Quiz စတင်ရန်\" ကိုနှိပ်ပါ\n"
    "၂\\. အကြောင်းအရာ ရွေးချယ်ပါ\n"
    "၃\\. မေးခွန်းအမျိုးအစား ရွေးချယ်ပါ\n"
    "၄\\. မေးခွန်း ၁၀ ခုဖြေဆိုပါ\n"
    "၅\\. ရလဒ်ကြည့်ရှုပါ"
)


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(HELP_TEXT, parse_mode="MarkdownV2")


async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """/start — directly starts quiz, shows topic selection."""
    context.user_data.clear()
    keyboard = _build_topic_keyboard()
    await update.message.reply_text(
        "ဓာတုဗေဒ လေ့ကျင့်ခန်း Bot မှ ကြိုဆိုပါတယ်! 🧪\n\nအကြောင်းအရာ ရွေးချယ်ပါ:",
        reply_markup=keyboard,
    )
    return TOPIC


async def menu_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """/menu — shows main menu and ends any active conversation."""
    await send_main_menu(update.effective_chat.id, context)
    return ConversationHandler.END


def _build_topic_keyboard():
    return InlineKeyboardMarkup(
        [
            [InlineKeyboardButton("🧬 အော်ဂဲနစ် ဓာတုဗေဒ", callback_data="topic:organic_chemistry")],
            [InlineKeyboardButton("⚗️ အော်ဂဲနစ်မဟုတ် ဓာတုဗေဒ", callback_data="topic:inorganic_chemistry")],
            [InlineKeyboardButton("🔬 ရူပဓာတုဗေဒ", callback_data="topic:physical_chemistry")],
            [InlineKeyboardButton("🌐 အားလုံး", callback_data="topic:all")],
        ]
    )


async def send_main_menu(chat_id: int, context: ContextTypes.DEFAULT_TYPE):
    keyboard = InlineKeyboardMarkup(
        [
            [InlineKeyboardButton("🧪 Quiz စတင်ရန်", callback_data="start_quiz")],
            [
                InlineKeyboardButton("📊 ကျွန်ုပ်၏ရမှတ်", callback_data="my_score"),
                InlineKeyboardButton("🏆 ရမှတ်စာရင်း", callback_data="show_leaderboard"),
            ],
            [InlineKeyboardButton("ℹ️ အကူအညီ", callback_data="show_help")],
        ]
    )
    await context.bot.send_message(
        chat_id=chat_id,
        text="ပင်မ Menu\n\nအောက်ပါရွေးချယ်မှုများမှ ရွေးချယ်ပါ:",
        reply_markup=keyboard,
    )


async def handle_menu_callbacks(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    user_id = update.effective_user.id
    data = query.data

    if data == "my_score":
        text = build_score_text(user_id)
        await query.edit_message_text(text)
    elif data == "show_leaderboard":
        text = build_leaderboard_text()
        await query.edit_message_text(text)
    elif data == "show_help":
        await query.edit_message_text(HELP_TEXT, parse_mode="MarkdownV2")

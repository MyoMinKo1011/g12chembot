from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes
from handlers import TOPIC, MODE
from handlers.quiz import TOPIC_NAMES_MM


async def show_topics(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    keyboard = InlineKeyboardMarkup(
        [
            [InlineKeyboardButton("🧬 အော်ဂဲနစ် ဓာတုဗေဒ", callback_data="topic:organic_chemistry")],
            [InlineKeyboardButton("⚗️ အော်ဂဲနစ်မဟုတ် ဓာတုဗေဒ", callback_data="topic:inorganic_chemistry")],
            [InlineKeyboardButton("🔬 ရူပဓာတုဗေဒ", callback_data="topic:physical_chemistry")],
            [InlineKeyboardButton("🌐 အားလုံး", callback_data="topic:all")],
        ]
    )

    await query.edit_message_text("အကြောင်းအရာ ရွေးချယ်ပါ:", reply_markup=keyboard)
    return TOPIC


async def select_topic(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    topic = query.data.split(":", 1)[1]
    context.user_data["selected_topic"] = topic

    keyboard = InlineKeyboardMarkup(
        [
            [InlineKeyboardButton("📝 ရွေးချယ်ဖြေဆိုခြင်း", callback_data="mode:mcq")],
            [InlineKeyboardButton("✏️ ကွက်လက်ဖြည့်ခြင်း", callback_data="mode:fill_blank")],
            [InlineKeyboardButton("✅❌ မှန် / မှား", callback_data="mode:true_false")],
        ]
    )

    topic_mm = TOPIC_NAMES_MM.get(topic, topic)
    await query.edit_message_text(
        f"အကြောင်းအရာ: *{topic_mm}*\nမေးခွန်းအမျိုးအစား ရွေးချယ်ပါ:",
        parse_mode="Markdown",
        reply_markup=keyboard,
    )
    return MODE

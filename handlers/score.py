from telegram import Update
from telegram.ext import ContextTypes
from database.scores import get_user_stats
from config import QUESTIONS_PER_SESSION


def build_score_text(user_id: int) -> str:
    row = get_user_stats(user_id)
    if not row:
        return (
            r"📊 ကျွန်ုပ်၏ရမှတ်" + "\n\n"
            "Quiz တစ်ခုမှ မဖြေရသေးပါ။\n"
            "ရမှတ်ကြည့်ရန် Quiz စတင်ပါ။"
        )

    quizzes = row["total_attempts"] // QUESTIONS_PER_SESSION
    accuracy = round(row["total_correct"] / row["total_attempts"] * 100) if row["total_attempts"] > 0 else 0
    return (
        r"📊 ကျွန်ုပ်၏ရမှတ်" + "\n\n"
        f"ဖြေဆိုခဲ့သည့် Quiz: {quizzes}\n"
        f"မှန်သောအဖြေ: {row['total_correct']} / {row['total_attempts']}\n"
        f"တိကျမှု: {accuracy}%"
    )


async def score_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = build_score_text(update.effective_user.id)
    await update.message.reply_text(text, parse_mode="Markdown")

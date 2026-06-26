from telegram import Update
from telegram.ext import ContextTypes
from database.scores import get_leaderboard


def build_leaderboard_text(limit: int = 10) -> str:
    rows = get_leaderboard(limit)
    if not rows:
        return "🏆 ရမှတ်စာရင်း\n\nရမှတ်မရှိသေးပါ။ ပထမဆုံးဖြေဆိုသူဖြစ်ပါစေ။"

    lines = ["🏆 ရမှတ်စာရင်း\n"]
    medals = {0: "🥇", 1: "🥈", 2: "🥉"}
    for i, row in enumerate(rows):
        medal = medals.get(i, f"  {i + 1}.")
        accuracy = round(row["total_correct"] / row["total_attempts"] * 100) if row["total_attempts"] > 0 else 0
        lines.append(f"{medal} *{row['username']}* — {row['total_correct']} မှန် ({accuracy}%)")

    return "\n".join(lines)


async def leaderboard_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = build_leaderboard_text()
    await update.message.reply_text(text, parse_mode="Markdown")

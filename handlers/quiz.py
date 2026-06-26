import json
import os
import random
import shutil
from difflib import SequenceMatcher
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes, ConversationHandler
from config import (
    QUESTIONS_PATH,
    BUNDLED_QUESTIONS,
    QUESTIONS_PER_SESSION,
    FUZZY_THRESHOLD,
    ADMIN_IDS,
)
from database.scores import upsert_score
from handlers import TOPIC, QUIZ, RESULT

SESSION_KEY = "quiz_session"

TOPIC_NAMES_MM = {
    "organic_chemistry": "အော်ဂဲနစ် ဓာတုဗေဒ",
    "inorganic_chemistry": "အော်ဂဲနစ်မဟုတ် ဓာတုဗေဒ",
    "physical_chemistry": "ရူပဓာတုဗေဒ",
    "all": "အားလုံး",
}

MODE_NAMES_MM = {
    "mcq": "ရွေးချယ်ဖြေဆိုခြင်း",
    "fill_blank": "ကွက်လက်ဖြည့်ခြင်း",
    "true_false": "မှန် / မှား",
}

MODE_LABELS = {
    "mcq": "📝 ရွေးချယ်ဖြေဆိုခြင်း",
    "fill_blank": "✏️ ကွက်လက်ဖြည့်ခြင်း",
    "true_false": "✅❌ မှန် / မှား",
}


def load_questions():
    if not os.path.exists(QUESTIONS_PATH):
        os.makedirs(os.path.dirname(QUESTIONS_PATH), exist_ok=True)
        if os.path.exists(BUNDLED_QUESTIONS):
            shutil.copy(BUNDLED_QUESTIONS, QUESTIONS_PATH)
    with open(QUESTIONS_PATH, "r") as f:
        return json.load(f)


def get_session(context: ContextTypes.DEFAULT_TYPE):
    return context.user_data.get(SESSION_KEY)


def set_session(context: ContextTypes.DEFAULT_TYPE, session: dict):
    context.user_data[SESSION_KEY] = session


def clear_session(context: ContextTypes.DEFAULT_TYPE):
    context.user_data.pop(SESSION_KEY, None)


def fuzzy_match(user_answer: str, correct_answer) -> bool:
    if isinstance(correct_answer, list):
        answers = correct_answer
    else:
        answers = [correct_answer]
    a = user_answer.strip().lower()
    for ans in answers:
        b = ans.strip().lower()
        if a == b:
            return True
        if len(a) > 2 and SequenceMatcher(None, a, b).ratio() >= FUZZY_THRESHOLD:
            return True
    return False


def _build_mcq_keyboard(options):
    keyboard = []
    row = []
    for i, opt in enumerate(options):
        row.append(InlineKeyboardButton(opt, callback_data=f"answer:{i}"))
        if len(row) == 2:
            keyboard.append(row)
            row = []
    if row:
        keyboard.append(row)
    return InlineKeyboardMarkup(keyboard)


def _build_tf_keyboard():
    return InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton("မှန် ✅", callback_data="answer:true"),
                InlineKeyboardButton("မှား ❌", callback_data="answer:false"),
            ]
        ]
    )


def _build_result_keyboard():
    return InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton("🔄 ထပ်လုပ်ရန်", callback_data="play_again"),
                InlineKeyboardButton("🏠 မီနူး", callback_data="back_menu"),
            ],
            [InlineKeyboardButton("ℹ️ အကူအညီ", callback_data="show_help")],
        ]
    )


def _build_summary_text(session: dict) -> str:
    lines = ["📋 Quiz အကျဉ်းချုပ်\n"]
    for i, ans in enumerate(session.get("answers", []), 1):
        if ans["is_correct"]:
            lines.append(
                f"{i}. {ans['question']}\n"
                f"    သင့်အဖြေ: {ans['user_answer']} ✅"
            )
        else:
            lines.append(
                f"{i}. {ans['question']}\n"
                f"    သင့်အဖြေ: {ans['user_answer']} ❌\n"
                f"    အဖြေမှန်: {ans['correct_answer']}"
            )
    return "\n\n".join(lines)


async def start_quiz(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    user_id = update.effective_user.id

    topic = context.user_data.get("selected_topic")
    mode = context.user_data.get("selected_mode")

    questions_data = load_questions()

    if topic == "all":
        all_qs = []
        for t_key, t_data in questions_data.items():
            all_qs.extend(t_data.get(mode, []))
        q_list = all_qs
    else:
        q_list = questions_data.get(topic, {}).get(mode, [])

    if not q_list:
        await query.edit_message_text("❌ ဤအကြောင်းအရာနှင့် အမျိုးအစားအတွက် မေးခွန်းများ မရှိပါ။")
        return None

    count = min(len(q_list), QUESTIONS_PER_SESSION)
    shuffled = random.sample(q_list, count)

    session = {
        "topic": topic,
        "mode": mode,
        "questions": shuffled,
        "current_index": 0,
        "correct_count": 0,
        "answers": [],
    }
    set_session(context, session)

    await query.delete_message()
    await _send_current_question(user_id, context)
    return QUIZ


async def _send_current_question(user_id: int, context: ContextTypes.DEFAULT_TYPE):
    session = get_session(context)
    if not session:
        return

    idx = session["current_index"]
    q = session["questions"][idx]
    total = len(session["questions"])

    progress = f"မေးခွန်း {idx + 1} / {total}"
    mode_label = MODE_LABELS.get(session["mode"], "")

    text = f"{progress} — {mode_label}\n\n{q['question']}"

    if session["mode"] == "mcq":
        keyboard = _build_mcq_keyboard(q["options"])
        await context.bot.send_message(chat_id=user_id, text=text, reply_markup=keyboard)
    elif session["mode"] == "true_false":
        keyboard = _build_tf_keyboard()
        await context.bot.send_message(chat_id=user_id, text=text, reply_markup=keyboard)
    elif session["mode"] == "fill_blank":
        await context.bot.send_message(
            chat_id=user_id,
            text=f"{text}\n\n(အောက်တွင် အဖြေရိုက်ထည့်ပါ)",
        )


async def handle_callback_answer(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query

    session = get_session(context)
    if not session:
        await query.answer()
        await query.edit_message_text("Quiz session မရှိပါ။ /start ဖြင့် စတင်ပါ။")
        return ConversationHandler.END

    data = query.data
    _, value = data.split(":", 1)

    idx = session["current_index"]
    q = session["questions"][idx]

    is_correct = False
    user_answer = ""
    correct_answer = ""

    if session["mode"] == "mcq":
        is_correct = int(value) == q["answer"]
        user_answer = q["options"][int(value)]
        correct_answer = q["options"][q["answer"]]
    elif session["mode"] == "true_false":
        is_correct = (value == "true") == q["answer"]
        user_answer = "မှန်" if value == "true" else "မှား"
        correct_answer = "မှန်" if q["answer"] else "မှား"

    if is_correct:
        session["correct_count"] += 1
        await query.answer("✅ မှန်ပါသည်!", show_alert=False)
    else:
        await query.answer("❌ မှားပါသည်!", show_alert=False)

    session.setdefault("answers", []).append(
        {
            "question": q["question"],
            "user_answer": user_answer,
            "is_correct": is_correct,
            "correct_answer": correct_answer,
        }
    )

    session["current_index"] += 1
    user_id = update.effective_user.id

    if session["current_index"] >= len(session["questions"]):
        return await _show_result(update, context, is_callback=True)

    try:
        await query.delete_message()
    except Exception:
        pass
    await _send_current_question(user_id, context)
    return QUIZ


async def handle_text_answer(update: Update, context: ContextTypes.DEFAULT_TYPE):
    session = get_session(context)
    if not session:
        return ConversationHandler.END
    if session["mode"] != "fill_blank":
        await update.message.reply_text("ဤမေးခွန်းကို ခလုတ်များဖြင့် ဖြေဆိုပါ။")
        return QUIZ

    idx = session["current_index"]
    q = session["questions"][idx]
    user_answer = update.message.text

    is_correct = fuzzy_match(user_answer, q["answer"])

    correct = q["answer"]
    if isinstance(correct, list):
        correct_answer = correct[0]
    else:
        correct_answer = correct

    if is_correct:
        session["correct_count"] += 1
        await update.message.reply_text("✅ မှန်ပါသည်!")
    else:
        await update.message.reply_text(f"❌ မှားပါသည်! အဖြေမှန်: {correct_answer}")

    session.setdefault("answers", []).append(
        {
            "question": q["question"],
            "user_answer": user_answer,
            "is_correct": is_correct,
            "correct_answer": correct_answer,
        }
    )

    session["current_index"] += 1

    if session["current_index"] >= len(session["questions"]):
        return await _show_result(update, context, is_callback=False)

    await _send_current_question(update.effective_user.id, context)
    return QUIZ


async def _show_result(update: Update, context: ContextTypes.DEFAULT_TYPE, is_callback: bool):
    session = get_session(context)
    if not session:
        return ConversationHandler.END

    # Send quiz summary first
    summary_text = _build_summary_text(session)
    if is_callback:
        await context.bot.send_message(chat_id=update.effective_chat.id, text=summary_text)
    else:
        await update.message.reply_text(summary_text)

    total = len(session["questions"])
    correct = session["correct_count"]
    percentage = round(correct / total * 100) if total > 0 else 0

    user_id = update.effective_user.id
    username = update.effective_user.full_name or update.effective_user.username or "Anonymous"
    upsert_score(user_id, username, correct, total)

    if percentage >= 80:
        emoji = "🏆"
    elif percentage >= 60:
        emoji = "👍"
    elif percentage >= 40:
        emoji = "📚"
    else:
        emoji = "💪"

    topic_mm = TOPIC_NAMES_MM.get(session["topic"], session["topic"])
    mode_mm = MODE_NAMES_MM.get(session["mode"], session["mode"])

    text = (
        f"{emoji} Quiz ပြီးဆုံးပါပြီ!\n\n"
        f"အကြောင်းအရာ: {topic_mm}\n"
        f"အမျိုးအစား: {mode_mm}\n"
        f"ရမှတ်: {correct} / {total} ({percentage}%)\n"
    )

    if is_callback:
        await context.bot.send_message(
            chat_id=update.effective_chat.id,
            text=text,
            reply_markup=_build_result_keyboard(),
        )
    else:
        await update.message.reply_text(text, reply_markup=_build_result_keyboard())

    clear_session(context)
    return RESULT


async def handle_result_action(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    if query.data == "show_help":
        from handlers.menu import HELP_TEXT

        await context.bot.send_message(
            chat_id=update.effective_chat.id,
            text=HELP_TEXT,
            parse_mode="MarkdownV2",
        )
        return RESULT

    await query.delete_message()

    if query.data == "play_again":
        from telegram import InlineKeyboardButton, InlineKeyboardMarkup

        keyboard = InlineKeyboardMarkup(
            [
                [InlineKeyboardButton("🧬 အော်ဂဲနစ် ဓာတုဗေဒ", callback_data="topic:organic_chemistry")],
                [InlineKeyboardButton("⚗️ အော်ဂဲနစ်မဟုတ် ဓာတုဗေဒ", callback_data="topic:inorganic_chemistry")],
                [InlineKeyboardButton("🔬 ရူပဓာတုဗေဒ", callback_data="topic:physical_chemistry")],
                [InlineKeyboardButton("🌐 အားလုံး", callback_data="topic:all")],
            ]
        )
        await context.bot.send_message(
            chat_id=update.effective_chat.id,
            text="အကြောင်းအရာ ရွေးချယ်ပါ:",
            reply_markup=keyboard,
        )
        return TOPIC
    else:
        from handlers.menu import send_main_menu

        await send_main_menu(update.effective_chat.id, context)
        return ConversationHandler.END


async def reload_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    if user_id not in ADMIN_IDS:
        await update.message.reply_text("❌ ဤ command ကို အသုံးပြုခွင့် မရှိပါ။")
        return

    load_questions()
    await update.message.reply_text("✅ မေးခွန်းများ ပြန်လည်ရယူပြီးပါပြီ!")

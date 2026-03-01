import re
import asyncio
from telegram import (
    Update,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    ChatPermissions,
)
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    ContextTypes,
    filters,
)

BOT_TOKEN = "8049920837:AAFnLVV87x9GNCyzJhEQAhOPLQVayBr2i18"

# ===== STORAGE =====
group_settings = {}
text_limits = {}
approved_users = {}
warn_delete_time = {}
anti_tag_timer = {}

bad_words = ["gali1", "gali2", "abuse"]

# ================= HELP MENU =================

async def help_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = [
        [InlineKeyboardButton("🚫 NoAbuse", callback_data="noabuse"),
         InlineKeyboardButton("🔗 NoLink", callback_data="nolink")],

        [InlineKeyboardButton("🖼 NoMedia", callback_data="nomedia"),
         InlineKeyboardButton("📞 NoPhone", callback_data="nophone")],

        [InlineKeyboardButton("#️⃣ NoHash", callback_data="nohash"),
         InlineKeyboardButton("@ NoUser", callback_data="nouser")],

        [InlineKeyboardButton("⏩ NoFwd", callback_data="nofwd"),
         InlineKeyboardButton("📝 TextLimit", callback_data="textlimit")],

        [InlineKeyboardButton("🚫 NoTag", callback_data="notag"),
         InlineKeyboardButton("✅ Approval", callback_data="approval")],

        [InlineKeyboardButton("🧹 Purge", callback_data="purge")]
    ]

    await update.message.reply_text(
        "Help Menu\nSelect feature to Enable/Disable",
        reply_markup=InlineKeyboardMarkup(keyboard),
    )

async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    chat_id = query.message.chat.id
    feature = query.data

    group_settings.setdefault(chat_id, {})
    current = group_settings[chat_id].get(feature, False)
    group_settings[chat_id][feature] = not current

    status = "Enabled ✅" if not current else "Disabled ❌"

    await query.edit_message_text(f"{feature.upper()} {status}")

# ================= WARN SYSTEM =================

async def send_warn(update, context, reason="Rule Violation"):
    chat_id = update.effective_chat.id
    user = update.message.from_user
    name = user.first_name  # NO MENTION

    warn_msg = await update.message.reply_text(
        f"⚠️ Warning\nUser: {name}\nReason: {reason}"
    )

    seconds = warn_delete_time.get(chat_id, 10)

    await asyncio.sleep(seconds)

    try:
        await warn_msg.delete()
    except:
        pass

async def set_warntimer(update: Update, context: ContextTypes.DEFAULT_TYPE):
    seconds = int(context.args[0])
    warn_delete_time[update.effective_chat.id] = seconds
    await update.message.reply_text(f"Warn delete timer set to {seconds}s")

# ================= ANTITAG TIMER =================

async def set_notag_timer(update: Update, context: ContextTypes.DEFAULT_TYPE):
    seconds = int(context.args[0])
    anti_tag_timer[update.effective_chat.id] = seconds
    await update.message.reply_text(f"NoTag timer set to {seconds}s")

# ================= TEXT LIMIT =================

async def set_text_limit(update: Update, context: ContextTypes.DEFAULT_TYPE):
    limit = int(context.args[0])
    text_limits[update.effective_chat.id] = limit
    await update.message.reply_text(f"Text limit set to {limit}")

# ================= APPROVAL =================

async def approve(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.message.reply_to_message.from_user.id
    chat_id = update.effective_chat.id

    approved_users.setdefault(chat_id, set())
    approved_users[chat_id].add(user_id)

    await update.message.reply_text("User Approved ✅")

# ================= PURGE =================

async def purge(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not update.message.reply_to_message:
        return

    chat_id = update.effective_chat.id
    from_id = update.message.reply_to_message.message_id
    to_id = update.message.message_id

    for msg_id in range(from_id, to_id):
        try:
            await context.bot.delete_message(chat_id, msg_id)
        except:
            pass

    await update.message.delete()

# ================= MESSAGE CHECK =================

async def check_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    message = update.message
    if not message:
        return

    chat_id = update.effective_chat.id
    user_id = message.from_user.id
    text = message.text or ""

    if chat_id not in group_settings:
        return

    settings = group_settings[chat_id]

    # ===== APPROVAL =====
    if settings.get("approval"):
        if user_id not in approved_users.get(chat_id, set()):
            await message.delete()
            return

    # ===== NoLink =====
    if settings.get("nolink") and re.search(r"http[s]?://", text):
        await message.delete()
        await send_warn(update, context, "Links Not Allowed")
        return

    # ===== NoAbuse =====
    if settings.get("noabuse"):
        for word in bad_words:
            if word in text.lower():
                await message.delete()
                await send_warn(update, context, "Abuse Not Allowed")
                return

    # ===== NoMedia =====
    if settings.get("nomedia"):
        if message.photo or message.video or message.document:
            await message.delete()
            await send_warn(update, context, "Media Not Allowed")
            return

    # ===== NoPhone =====
    if settings.get("nophone") and re.search(r"\+?\d{10,13}", text):
        await message.delete()
        await send_warn(update, context, "Phone Not Allowed")
        return

    # ===== NoHash =====
    if settings.get("nohash") and "#" in text:
        await message.delete()
        await send_warn(update, context, "Hashtags Not Allowed")
        return

    # ===== NoUser =====
    if settings.get("nouser") and "@" in text:
        await message.delete()
        await send_warn(update, context, "Username Not Allowed")
        return

    # ===== NoFwd =====
    if settings.get("nofwd") and message.forward_date:
        await message.delete()
        return

    # ===== TextLimit =====
    if settings.get("textlimit"):
        limit = text_limits.get(chat_id, 200)
        if len(text) > limit:
            await message.delete()
            await send_warn(update, context, "Text Limit Exceeded")
            return

    # ===== AntiTag =====
    if settings.get("notag"):
        if (
            re.search(r"@\w+", text)
            or re.search(r"\b\d{8,}\b", text)
            or re.search(r"tg://user\?id=\d+", text)
        ):
            await message.delete()

            seconds = anti_tag_timer.get(chat_id, 0)
            if seconds > 0:
                await asyncio.sleep(seconds)
                try:
                    await message.delete()
                except:
                    pass
            return

# ================= MAIN =================

app = ApplicationBuilder().token(BOT_TOKEN).build()

app.add_handler(CommandHandler("help", help_menu))
app.add_handler(CommandHandler("setwarntimer", set_warntimer))
app.add_handler(CommandHandler("setnotagtimer", set_notag_timer))
app.add_handler(CommandHandler("settextlimit", set_text_limit))
app.add_handler(CommandHandler("approve", approve))
app.add_handler(CommandHandler("purge", purge))

app.add_handler(CallbackQueryHandler(button_handler))

app.add_handler(MessageHandler(filters.ALL, check_message))
app.add_handler(MessageHandler(filters.UpdateType.EDITED_MESSAGE, check_message))

print("Ultra Guardian Bot Running...")
app.run_polling()

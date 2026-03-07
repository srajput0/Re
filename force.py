
from telegram import Update, InlineKeyboardMarkup, InlineKeyboardButton
from telegram.ext import ContextTypes
from telegram.constants import ChatMemberStatus
import asyncio

# --- IN-MEMORY STORAGE ---
FORCE_GROUPS = {}  # {chat_id: bot_link}
VERIFIED_USERS = {} # {chat_id: set(user_id1, user_id2...)}

async def is_admin(chat, user_id):
    try:
        member = await chat.get_member(user_id)
        return member.status in [ChatMemberStatus.ADMINISTRATOR, ChatMemberStatus.OWNER]
    except:
        return False

async def force_on(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    user_id = update.effective_user.id

    if not await is_admin(update.effective_chat, user_id):
        await update.message.reply_text("❌ Sirf group admins ye command use kar sakte hain!")
        return

    if not context.args:
        await update.message.reply_text("⚠️ Sahi format use karein:\n`/forceon https://t.me/DusraBotUsername`")
        return

    target_bot_link = context.args[0]
    
    FORCE_GROUPS[chat_id] = target_bot_link
    VERIFIED_USERS[chat_id] = set()

    await update.message.reply_text(f"✅ **Force Start ON** kar diya gaya hai.\nAb naye messages ke liye sabhi ko is link par jana hoga:\n{target_bot_link}")

async def force_off(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    user_id = update.effective_user.id

    if not await is_admin(update.effective_chat, user_id):
        await update.message.reply_text("❌ Sirf group admins ye command use kar sakte hain!")
        return

    if chat_id in FORCE_GROUPS:
        del FORCE_GROUPS[chat_id]
        if chat_id in VERIFIED_USERS:
            del VERIFIED_USERS[chat_id]
        await update.message.reply_text("❌ **Force Start OFF** kar diya gaya hai.")
    else:
        await update.message.reply_text("ℹ️ Is group me Force Start pehle se off hai.")

async def check_force_status(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not update.message or not update.message.text:
        return

    chat_id = update.effective_chat.id
    user_id = update.effective_user.id

    if chat_id not in FORCE_GROUPS:
        return

    if await is_admin(update.effective_chat, user_id):
        return

    verified_set = VERIFIED_USERS.get(chat_id, set())
    if user_id in verified_set:
        return 

    # Agar verified nahi hai toh message delete karein
    try:
        await update.message.delete()
    except:
        pass 

    target_bot_link = FORCE_GROUPS[chat_id]

    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("Start Bot To Chat 🤖", callback_data=f"fverify_{user_id}")]
    ])

    warn_msg = await context.bot.send_message(
        chat_id=chat_id,
        text=f"Hey {update.effective_user.mention_html()}, is group me message karne ke liye aapko pehle ek bot start karna hoga! 🚫",
        reply_markup=keyboard,
        parse_mode="HTML"
    )

    # 10 Second baad warning delete karne ka logic
    async def delete_after(bot, cid, mid):
        await asyncio.sleep(10)
        try:
            await bot.delete_message(chat_id=cid, message_id=mid)
        except:
            pass
            
    asyncio.create_task(delete_after(context.bot, chat_id, warn_msg.message_id))

async def force_verify_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    data = query.data.split("_")
    target_user_id = int(data[1])
    clicker_user_id = query.from_user.id
    chat_id = query.message.chat.id

    if target_user_id != clicker_user_id:
        await query.answer("❌ Ye warning aapke liye nahi hai!", show_alert=True)
        return

    if chat_id not in FORCE_GROUPS:
        await query.answer("ℹ️ Is group me ab force start band hai.", show_alert=True)
        return

    target_bot_link = FORCE_GROUPS[chat_id]

    if chat_id not in VERIFIED_USERS:
        VERIFIED_USERS[chat_id] = set()
    VERIFIED_USERS[chat_id].add(clicker_user_id)

    await query.answer(url=target_bot_link)
    try:
        await query.message.delete()
    except:
        pass

from pyrogram import Client, filters
from pyrogram.types import InlineKeyboardMarkup, InlineKeyboardButton, CallbackQuery
from pyrogram.enums import ChatMemberStatus
import asyncio

# --- IN-MEMORY STORAGE ---
# Note: Real bot ke liye isko database.py me save karna behtar hai (MongoDB me).
# Abhi ke liye hum variables me save kar rahe hain.
FORCE_GROUPS = {}  # {chat_id: bot_link}
VERIFIED_USERS = {} # {chat_id: set(user_id1, user_id2...)}


async def is_admin(client, chat_id, user_id):
    try:
        member = await client.get_chat_member(chat_id, user_id)
        return member.status in [ChatMemberStatus.ADMINISTRATOR, ChatMemberStatus.OWNER]
    except:
        return False

# Command: /forceon [bot_link]
@Client.on_message(filters.command("forceon") & filters.group)
async def enable_force(client, message):
    chat_id = message.chat.id
    user_id = message.from_user.id

    if not await is_admin(client, chat_id, user_id):
        return await message.reply("❌ Sirf group admins ye command use kar sakte hain!")

    if len(message.command) < 2:
        return await message.reply("⚠️ Sahi format use karein:\n`/forceon https://t.me/DusraBotUsername`")

    target_bot_link = message.command[1]
    
    # Group ke liye force on aur link set karein
    FORCE_GROUPS[chat_id] = target_bot_link
    VERIFIED_USERS[chat_id] = set() # Naya set banayein is group ke liye

    await message.reply(f"✅ **Force Start ON** kar diya gaya hai.\nAb naye messages ke liye sabhi ko is link par jana hoga:\n{target_bot_link}")


# Command: /forceoff
@Client.on_message(filters.command("forceoff") & filters.group)
async def disable_force(client, message):
    chat_id = message.chat.id
    user_id = message.from_user.id

    if not await is_admin(client, chat_id, user_id):
        return await message.reply("❌ Sirf group admins ye command use kar sakte hain!")

    if chat_id in FORCE_GROUPS:
        del FORCE_GROUPS[chat_id]
        if chat_id in VERIFIED_USERS:
            del VERIFIED_USERS[chat_id]
        await message.reply("❌ **Force Start OFF** kar diya gaya hai.")
    else:
        await message.reply("ℹ️ Is group me Force Start pehle se off hai.")


# Main Chat Logic (Group=10)
@Client.on_message(filters.group & ~filters.bot, group=10)
async def check_force_status(client, message):
    chat_id = message.chat.id
    user_id = message.from_user.id

    # 1. Check karein ki is group me force on hai ya nahi
    if chat_id not in FORCE_GROUPS:
        return

    # 2. Admins ko bypass karo
    if await is_admin(client, chat_id, user_id):
        return

    # 3. Check karein ki user verified hai ya nahi
    verified_set = VERIFIED_USERS.get(chat_id, set())
    if user_id in verified_set:
        return # User pehle hi button daba chuka hai, usko message karne do

    # 4. User verified nahi hai -> Message delete aur warning
    try:
        await message.delete()
    except:
        pass # Agar admin rights na ho

    target_bot_link = FORCE_GROUPS[chat_id]

    # Button setup (Dhyan dein: ye Callback data pass karega)
    keyboard = InlineKeyboardMarkup(
        [[InlineKeyboardButton("Start Bot To Chat 🤖", callback_data=f"verify_{user_id}")]]
    )

    warn_msg = await message.reply_text(
        f"Hey {message.from_user.mention}, is group me message karne ke liye aapko pehle ek bot start karna hoga! 🚫",
        reply_markup=keyboard
    )

    # 10 second baad warning delete (kachara saaf)
    await asyncio.sleep(10)
    try:
        await warn_msg.delete()
    except:
        pass


# Callback Query Handler (Jab user button dabata hai)
@Client.on_callback_query(filters.regex(r"^verify_"))
async def verify_user_button(client, callback_query):
    # Data nikalna
    data = callback_query.data.split("_")
    target_user_id = int(data[1])
    clicker_user_id = callback_query.from_user.id
    chat_id = callback_query.message.chat.id

    # 1. Check karo ki jiski warning hai, wahi button daba raha hai
    if target_user_id != clicker_user_id:
        return await callback_query.answer("❌ Ye warning aapke liye nahi hai!", show_alert=True)

    # 2. Check group force status
    if chat_id not in FORCE_GROUPS:
        return await callback_query.answer("ℹ️ Is group me ab force start band hai.", show_alert=True)

    target_bot_link = FORCE_GROUPS[chat_id]

    # 3. User ko verified mark karo
    if chat_id not in VERIFIED_USERS:
        VERIFIED_USERS[chat_id] = set()
    VERIFIED_USERS[chat_id].add(clicker_user_id)

    # 4. User ko bot ka link dikhao (alert me) aur warning message delete kardo
    await callback_query.answer(url=target_bot_link) # Ye seedha us bot par le jayega
    
    try:
        await callback_query.message.delete()
    except:
        pass



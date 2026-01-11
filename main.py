from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.constants import ChatMemberStatus, ParseMode
from telegram.ext import ContextTypes
from telegram.error import BadRequest, Forbidden
from database import groups_col, add_user, increment_group_join_count

# ================= 1. ADD CHANNEL (/addreq) =================
async def add_req_channel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """
    Command: /addreq @ChannelUsername
    Description: Adds a channel to the requirement list.
    """
    chat = update.effective_chat
    user = update.effective_user
    args = context.args

    if chat.type == 'private':
        await update.message.reply_text("❌ Use this in a Group.")
        return

    # Admin Check
    try:
        mem = await chat.get_member(user.id)
        if mem.status not in ['administrator', 'creator']:
            await update.message.reply_text("❌ Only Admins can use this.")
            return
    except: return

    if len(args) < 1:
        await update.message.reply_text("⚠️ **Usage:** `/addreq @ChannelUsername`", parse_mode=ParseMode.MARKDOWN)
        return

    username = args[0].split('/')[-1].replace('@', '').strip()

    try:
        target_chat = await context.bot.get_chat(f"@{username}")
        
        # Check if Bot is Admin in Channel
        try:
            bot_mem = await target_chat.get_member(context.bot.id)
            if bot_mem.status != ChatMemberStatus.ADMINISTRATOR:
                await update.message.reply_text(f"❌ **Error:** I am not ADMIN in @{username}.\nPlease promote me first!")
                return
        except:
             await update.message.reply_text(f"❌ **Error:** I cannot access @{username}. Make me Admin there first!")
             return

        # New Channel Object
        new_channel = {
            "id": target_chat.id,
            "title": target_chat.title,
            "link": f"https://t.me/{username}",
            "username": username
        }

        # Add to Database (Array using $addToSet to avoid duplicates)
        groups_col.update_one(
            {"chat_id": chat.id},
            {
                "$set": {"req_active": True, "group_title": chat.title},
                "$addToSet": {"req_channels": new_channel}, # List me add karega
                "$setOnInsert": {"approved_count": 0}
            },
            upsert=True
        )

        await update.message.reply_text(
            f"✅ **Channel Added Successfully!**\n\n"
            f"📢 **Title:** {target_chat.title}\n"
            f"🔗 **Link:** @{username}\n\n"
            f"Users must now join this channel too."
        )

    except Exception as e:
        await update.message.reply_text(f"❌ Error: {e}")

# ================= 2. REMOVE CHANNEL (/removereq) =================
async def remove_req_channel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """
    Command: /removereq @ChannelUsername
    """
    chat = update.effective_chat
    user = update.effective_user
    args = context.args

    # Admin Check
    try:
        mem = await chat.get_member(user.id)
        if mem.status not in ['administrator', 'creator']:
            return
    except: return

    if len(args) < 1:
        await update.message.reply_text("⚠️ **Usage:** `/removereq @ChannelUsername`")
        return

    username = args[0].replace('@', '').strip()

    # Remove from Array
    result = groups_col.update_one(
        {"chat_id": chat.id},
        {"$pull": {"req_channels": {"username": username}}} # Username match karke hatayega
    )

    if result.modified_count > 0:
        await update.message.reply_text(f"🗑️ **Removed @{username} from requirements.**")
    else:
        await update.message.reply_text(f"⚠️ Channel @{username} was not found in the list.")

# ================= 3. VIEW SETTINGS (/settings) =================
async def settings(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat = update.effective_chat
    
    if chat.type == 'private': return

    data = groups_col.find_one({"chat_id": chat.id})
    if not data or not data.get("req_active"):
        await update.message.reply_text("⚙️ **Settings:** No active setup.")
        return

    channels = data.get("req_channels", [])
    channel_list = "\n".join([f"• [{c['title']}]({c['link']})" for c in channels])

    msg = (
        f"⚙️ **Join Request Settings**\n\n"
        f"🛡️ **Status:** Active\n"
        f"📊 **Approved Users:** {data.get('approved_count', 0)}\n\n"
        f"📋 **Required Channels:**\n{channel_list if channels else 'None'}"
    )
    await update.message.reply_text(msg, parse_mode=ParseMode.MARKDOWN, disable_web_page_preview=True)


# ================= 4. MULTI-CHANNEL HANDLER =================
async def handle_join_request(update: Update, context: ContextTypes.DEFAULT_TYPE):
    req = update.chat_join_request
    user = req.from_user
    chat = req.chat

    add_user(user) # Global Stats

    data = groups_col.find_one({"chat_id": chat.id})
    if not data or not data.get("req_active"): return

    # Get List of Channels
    req_channels = data.get("req_channels", [])
    if not req_channels: return

    missing_channels = []

    # Check ALL channels
    for ch in req_channels:
        try:
            mem = await context.bot.get_chat_member(ch['id'], user.id)
            if mem.status not in ['member', 'administrator', 'creator']:
                missing_channels.append(ch)
        except BadRequest:
            # Agar bot kisi channel se kick ho gaya, to use ignore karein ya error log karein
            pass

    if not missing_channels:
        # ✅ Sab Join Hai -> Approve
        await req.approve()
        increment_group_join_count(chat.id)
        try: await context.bot.send_message(user.id, f"✅ **Approved!**\nWelcome to {chat.title}.")
        except: pass
    else:
        # ❌ Kuch Missing Hai -> Send Buttons
        buttons = []
        for ch in missing_channels:
            buttons.append([InlineKeyboardButton(f"🚀 Join {ch['title']}", url=ch['link'])])
        
        buttons.append([InlineKeyboardButton("✅ VERIFY & JOIN", callback_data=f"check_join_{chat.id}")])

        msg_text = (
            f"👋 <b>Hello {user.first_name}!</b>\n\n"
            f"🔒 To join <b>{chat.title}</b>, you must join the following channels:\n"
        )

        try:
            await context.bot.send_message(user.id, msg_text, reply_markup=InlineKeyboardMarkup(buttons), parse_mode=ParseMode.HTML)
        except: pass


# ================= 5. BUTTON VERIFICATION =================
async def verify_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    user = query.from_user
    data = query.data

    if not data.startswith("check_join_"): return

    target_group_id = int(data.split("_")[2])
    
    group_data = groups_col.find_one({"chat_id": target_group_id})
    if not group_data:
        await query.answer("❌ Setup Removed.", show_alert=True)
        return

    req_channels = group_data.get("req_channels", [])
    still_missing = False

    # Re-Check Logic
    for ch in req_channels:
        try:
            mem = await context.bot.get_chat_member(ch['id'], user.id)
            if mem.status not in ['member', 'administrator', 'creator']:
                still_missing = True
                break
        except: pass

    if not still_missing:
        # ✅ Approved
        try:
            await context.bot.approve_chat_join_request(chat_id=target_group_id, user_id=user.id)
            increment_group_join_count(target_group_id)
            await query.edit_message_text(f"✅ **Access Granted!**\n\nYou have been added to the group.")
        except BadRequest:
            await query.edit_message_text("⚠️ Already approved or Request expired.")
    else:
        # ❌ Still Pending
        await query.answer("❌ You haven't joined ALL channels yet!", show_alert=True)
        

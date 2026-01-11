from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.constants import ChatMemberStatus, ParseMode
from telegram.ext import ContextTypes
from telegram.error import BadRequest, Forbidden
from database import groups_col, add_user, increment_group_join_count, get_global_stats

# OWNER ID (Apni Telegram ID yahan dalein Global Stats dekhne ke liye)
OWNER_ID = 123456789 

# ================= 1. ADMIN: SET CHANNEL (/setreq) =================
async def set_req_channel(update: Update, context: ContextTypes.DEFAULT_TYPE):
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
        await update.message.reply_text("⚠️ **Usage:** `/setreq @ChannelName`", parse_mode=ParseMode.MARKDOWN)
        return

    username = args[0].split('/')[-1].replace('@', '').strip()

    try:
        target_chat = await context.bot.get_chat(f"@{username}")
        bot_mem = await target_chat.get_member(context.bot.id)
        if bot_mem.status != ChatMemberStatus.ADMINISTRATOR:
            await update.message.reply_text(f"❌ **Error:** Make me ADMIN in @{username} first!")
            return

        # Save to DB (Initialize count if new)
        groups_col.update_one(
            {"chat_id": chat.id},
            {"$set": {
                "req_active": True,
                "req_channel_id": target_chat.id,
                "req_link": f"https://t.me/{username}",
                "req_title": target_chat.title,
                "group_title": chat.title
            }, "$setOnInsert": {"approved_count": 0}}, # Count 0 se start hoga
            upsert=True
        )

        await update.message.reply_text(
            f"✅ **Setup Complete!**\n\n"
            f"📢 **Target Channel:** {target_chat.title}\n"
            f"🔗 **Link:** https://t.me/{username}\n\n"
            f"👥 **Tracking:** Started!"
        )

    except Exception as e:
        await update.message.reply_text(f"❌ Error: {e}")

# ================= 2. STATUS COMMANDS (/status & /stats) =================

async def group_status(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Shows how many people joined THIS group via bot"""
    chat = update.effective_chat
    
    if chat.type == 'private':
        await update.message.reply_text("❌ Use inside a Group.")
        return

    data = groups_col.find_one({"chat_id": chat.id})
    if not data or not data.get("req_active"):
        await update.message.reply_text("⚠️ No active setup found.")
        return

    count = data.get("approved_count", 0)
    channel = data.get("req_title", "Unknown")
    
    msg = (
        f"📊 **Group Statistics**\n\n"
        f"🛡️ **System:** Active\n"
        f"📢 **Connected Channel:** {channel}\n"
        f"👥 **Users Approved:** `{count}` members"
    )
    await update.message.reply_text(msg, parse_mode=ParseMode.MARKDOWN)

async def bot_stats(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Global Stats (Only for Bot Owner)"""
    user = update.effective_user
    if user.id != OWNER_ID:
        return

    users, groups = get_global_stats()
    await update.message.reply_text(
        f"🌎 **Global Bot Statistics**\n\n"
        f"👤 **Total Users:** {users}\n"
        f"🛡️ **Active Groups:** {groups}"
    )

# ================= 3. AUTO HANDLER (Join Request) =================
async def handle_join_request(update: Update, context: ContextTypes.DEFAULT_TYPE):
    req = update.chat_join_request
    user = req.from_user
    chat = req.chat

    # Track User Globally
    add_user(user)

    data = groups_col.find_one({"chat_id": chat.id})
    if not data or not data.get("req_active"): return

    target_id = data.get("req_channel_id")
    target_link = data.get("req_link")
    target_title = data.get("req_title")

    try:
        mem = await context.bot.get_chat_member(target_id, user.id)

        if mem.status in ['member', 'administrator', 'creator']:
            # ✅ Already Joined -> Auto Approve
            await req.approve()
            increment_group_join_count(chat.id) # Count Badhao
            try: await context.bot.send_message(user.id, f"✅ **Approved!**\nWelcome to {chat.title}.")
            except: pass
        else:
            # ❌ Send Verification DM
            msg_text = (
                f"👋 <b>Hello {user.first_name}!</b>\n\n"
                f"🔒 <b>Request Pending for {chat.title}</b>\n"
                f"⚠️ You must join our channel to get approved.\n\n"
                f"📢 <b>Channel:</b> {target_title}"
            )
            kb = [
                [InlineKeyboardButton("🚀 JOIN CHANNEL", url=target_link)],
                [InlineKeyboardButton("✅ I HAVE JOINED", callback_data=f"check_join_{chat.id}")]
            ]
            try: await context.bot.send_message(user.id, msg_text, reply_markup=InlineKeyboardMarkup(kb), parse_mode=ParseMode.HTML)
            except: pass

    except Exception as e: print(f"Error: {e}")

# ================= 4. BUTTON HANDLER =================
async def verify_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    user = query.from_user
    data = query.data

    if not data.startswith("check_join_"): return

    target_group_id = int(data.split("_")[2])
    
    # Track User Interaction
    add_user(user)

    group_data = groups_col.find_one({"chat_id": target_group_id})
    if not group_data:
        await query.answer("❌ Setup Removed.", show_alert=True)
        return

    try:
        mem = await context.bot.get_chat_member(group_data['req_channel_id'], user.id)

        if mem.status in ['member', 'administrator', 'creator']:
            try:
                await context.bot.approve_chat_join_request(chat_id=target_group_id, user_id=user.id)
                increment_group_join_count(target_group_id) # Count Badhao +1 📈
                await query.edit_message_text(f"✅ **Access Granted!**\n\nYou have been added to the group.")
            except BadRequest:
                await query.edit_message_text("⚠️ Request expired or already approved.")
        else:
            await query.answer("❌ You haven't joined yet!", show_alert=True)

    except: await query.answer("❌ Error checking status.", show_alert=True)

# ================= 5. START / OFF =================
async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    add_user(update.effective_user) # Track User
    await update.message.reply_text("👋 **Bot is Online!**\n\nAdd me to group -> `/setreq @channel`\nCheck Stats -> `/status`")

async def off_req_channel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat = update.effective_chat
    groups_col.update_one({"chat_id": chat.id}, {"$set": {"req_active": False}})
    await update.message.reply_text("🔓 **Disabled!**")

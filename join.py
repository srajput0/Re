
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.constants import ChatMemberStatus, ParseMode
from telegram.ext import ContextTypes
from telegram.error import BadRequest, Forbidden
from database import groups_col, add_user, increment_group_join_count

# ================= 1. ADD CHANNEL (/addreq) =================
async def add_req_channel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """
    Adds a channel to the list. Supports Multiple Channels.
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
            await update.message.reply_text("❌ Only Group Admins can use this.")
            return
    except: return

    if len(args) < 1:
        await update.message.reply_text("⚠️ **Usage:** `/addreq @ChannelUsername`", parse_mode=ParseMode.MARKDOWN)
        return

    username = args[0].split('/')[-1].replace('@', '').strip()

    try:
        # 1. Get Chat Info
        target_chat = await context.bot.get_chat(f"@{username}")
        
        # 2. Check Bot's Status in that Channel
        try:
            bot_mem = await target_chat.get_member(context.bot.id)
            
            # 🛑 DEBUGGING: Agar Admin nahi hai to status batao
            if bot_mem.status != ChatMemberStatus.ADMINISTRATOR:
                await update.message.reply_text(
                    f"❌ **Access Denied!**\n\n"
                    f"🤖 **My Status:** `{bot_mem.status}`\n"
                    f"⚠️ **Required:** `administrator`\n\n"
                    f"👉 Please remove me and **Add again as Admin** in @{username}."
                )
                return

        except BadRequest as e:
            await update.message.reply_text(f"❌ **Error:** I cannot access the member list of @{username}.\nMake sure I am an **Admin** there.")
            return

        # 3. Add to Database
        new_channel = {
            "id": target_chat.id,
            "title": target_chat.title,
            "link": f"https://t.me/{username}",
            "username": username
        }

        groups_col.update_one(
            {"chat_id": chat.id},
            {
                "$set": {"req_active": True, "group_title": chat.title},
                "$addToSet": {"req_channels": new_channel}, 
                "$setOnInsert": {"approved_count": 0}
            },
            upsert=True
        )

        await update.message.reply_text(
            f"✅ **Channel Added Successfully!**\n\n"
            f"📢 **Title:** {target_chat.title}\n"
            f"🔗 **Link:** @{username}\n\n"
            f"Now users must join this channel too."
        )

    except BadRequest:
        await update.message.reply_text("❌ **Invalid Username!** Please check the channel link.")
    except Exception as e:
        await update.message.reply_text(f"❌ **Error:** {e}")

# ================= 2. REMOVE CHANNEL (/removereq) =================
async def remove_req_channel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """
    Removes a specific channel from the list.
    """
    chat = update.effective_chat
    user = update.effective_user
    args = context.args

    try:
        mem = await chat.get_member(user.id)
        if mem.status not in ['administrator', 'creator']: return
    except: return

    if len(args) < 1:
        await update.message.reply_text("⚠️ **Usage:** `/removereq @ChannelUsername`")
        return

    username = args[0].replace('@', '').strip()

    result = groups_col.update_one(
        {"chat_id": chat.id},
        {"$pull": {"req_channels": {"username": username}}} 
    )

    if result.modified_count > 0:
        await update.message.reply_text(f"🗑️ **Removed @{username} from requirements.**")
    else:
        await update.message.reply_text(f"⚠️ Channel @{username} not found in your list.")

# ================= 3. VIEW SETTINGS (/settings) =================
async def settings(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat = update.effective_chat
    if chat.type == 'private': return

    data = groups_col.find_one({"chat_id": chat.id})
    if not data or not data.get("req_active"):
        await update.message.reply_text("⚙️ **Settings:** No active setup.")
        return

    channels = data.get("req_channels", [])
    
    # List Format
    if channels:
        channel_list = "\n".join([f"• 📢 [{c['title']}]({c['link']})" for c in channels])
    else:
        channel_list = "No channels set."

    msg = (
        f"⚙️ **Join Request Configuration**\n\n"
        f"🛡️ **System Status:** ✅ Active\n"
        f"👥 **Total Approved:** {data.get('approved_count', 0)}\n\n"
        f"📋 **Required Channels:**\n{channel_list}"
    )
    await update.message.reply_text(msg, parse_mode=ParseMode.MARKDOWN, disable_web_page_preview=True)


# ================= 4. MULTI-CHANNEL HANDLER (Logic) =================
async def handle_join_request(update: Update, context: ContextTypes.DEFAULT_TYPE):
    req = update.chat_join_request
    user = req.from_user
    chat = req.chat

    add_user(user) 

    data = groups_col.find_one({"chat_id": chat.id})
    if not data or not data.get("req_active"): return

    req_channels = data.get("req_channels", [])
    if not req_channels: return

    missing_channels = []

    # Check Membership for ALL channels
    for ch in req_channels:
        try:
            mem = await context.bot.get_chat_member(ch['id'], user.id)
            if mem.status not in ['member', 'administrator', 'creator']:
                missing_channels.append(ch)
        except BadRequest:
            # Agar bot channel access nahi kar pa raha (kick ho gaya), to user ko mat roko
            continue

    if not missing_channels:
        # ✅ Sab Clear -> Approve
        try:
            await req.approve()
            increment_group_join_count(chat.id)
            await context.bot.send_message(user.id, f"✅ **Approved!**\nWelcome to {chat.title}.")
        except: pass
    else:
        # ❌ Pending -> Send Buttons
        buttons = []
        for ch in missing_channels:
            buttons.append([InlineKeyboardButton(f"🚀 Join {ch['title']}", url=ch['link'])])
        
        buttons.append([InlineKeyboardButton("✅ I HAVE JOINED", callback_data=f"check_join_{chat.id}")])

        msg_text = (
            f"👋 <b>Hello {user.first_name}!</b>\n\n"
            f"🔒 <b>Request Pending for {chat.title}</b>\n"
            f"⚠️ You must join {len(missing_channels)} more channel(s) to get access.\n"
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

    for ch in req_channels:
        try:
            mem = await context.bot.get_chat_member(ch['id'], user.id)
            if mem.status not in ['member', 'administrator', 'creator']:
                still_missing = True
                break
        except: pass

    if not still_missing:
        try:
            await context.bot.approve_chat_join_request(chat_id=target_group_id, user_id=user.id)
            increment_group_join_count(target_group_id)
            await query.edit_message_text(f"✅ **Access Granted!**\n\nYou have been added to the group.")
        except BadRequest:
            await query.edit_message_text("⚠️ Request expired or already approved.")
    else:
        await query.answer("❌ You haven't joined ALL channels yet!", show_alert=True)

# ================= 6. HELPERS =================
async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    add_user(update.effective_user)
    await update.message.reply_text("👋 **Bot is Online!**\n\nUse `/addreq @channel` in your group.")
    
# Missing functions ke liye dummy (Taki import error na aaye)
async def group_status(update, context): pass
async def bot_stats(update, context): pass

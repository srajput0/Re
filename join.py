
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.constants import ChatMemberStatus, ParseMode
from telegram.ext import ContextTypes
from telegram.error import BadRequest
from database import groups_col, add_user, log_approval, log_request_event, get_group_stats

# ================= 1. PROFESSIONAL START (/start) =================
async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    add_user(user)

    # Official Welcome Message
    txt = (
        f"👋 <b>Hello {user.first_name}!</b>\n\n"
        "I am an advanced <b>Group Gatekeeper Bot</b>. 🛡️\n"
        "I help admins manage join requests by asking users to join specific channels first.\n\n"
        "<b>✨ Features:</b>\n"
        "├ 🔗 <b>Multi-Channel Support</b>\n"
        "├ 📊 <b>Real-time Stats</b>\n"
        "└ 🤖 <b>Auto-Approval System</b>\n\n"
        "<i>Click the button below to add me to your group!</i>"
    )

    # Inline Buttons
    buttons = [
        [InlineKeyboardButton("➕ Add Me to Your Group", url=f"https://t.me/{context.bot.username}?startgroup=true")],
        [InlineKeyboardButton("📢 Updates Channel", url="https://t.me/YourUpdatesChannel")] # Yahan apna channel dalein
    ]

    await context.bot.send_message(
    chat_id=update.effective_chat.id, 
    text=txt, 
    reply_markup=InlineKeyboardMarkup(buttons), 
    parse_mode=ParseMode.HTML
    )


# ================= 2. ADD CHANNEL (/addreq) =================
async def add_req_channel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat = update.effective_chat
    user = update.effective_user
    args = context.args

    if chat.type == 'private':
        await update.message.reply_text("❌ <b>Use this in a Group.</b>", parse_mode=ParseMode.HTML)
        return

    # Admin Check
    try:
        mem = await chat.get_member(user.id)
        if mem.status not in ['administrator', 'creator']:
            await update.message.reply_text("❌ <b>Access Denied:</b> Admins only.", parse_mode=ParseMode.HTML)
            return
    except: return

    if len(args) < 1:
        await update.message.reply_text("⚠️ <b>Usage:</b> <code>/addreq @ChannelUsername</code>", parse_mode=ParseMode.HTML)
        return

    username = args[0].split('/')[-1].replace('@', '').strip()

    try:
        target_chat = await context.bot.get_chat(f"@{username}")
        
        # Check Bot Admin Status
        try:
            bot_mem = await target_chat.get_member(context.bot.id)
            if bot_mem.status != ChatMemberStatus.ADMINISTRATOR:
                await update.message.reply_text(
                    f"❌ <b>Error:</b> I am not an Admin in @{username}.\n"
                    "👉 <i>Please promote me to Admin in that channel first.</i>",
                    parse_mode=ParseMode.HTML
                )
                return
        except BadRequest as e:
            if "Member list is inaccessible" in str(e):
                await update.message.reply_text(
                    f"⚠️ <b>Permission Error in @{username}</b>\n\n"
                    "Telegram is blocking access.\n"
                    "👉 <b>Fix:</b> Remove me from the channel and <b>Add me again as Admin</b> manually.",
                    parse_mode=ParseMode.HTML
                )
                return
            raise e

        # Add to DB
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
                "$setOnInsert": {"approved_count": 0, "total_requests": 0}
            },
            upsert=True
        )

        await update.message.reply_text(
            f"✅ <b>Channel Added Successfully!</b>\n\n"
            f"📢 <b>Title:</b> {target_chat.title}\n"
            f"🔗 <b>Link:</b> @{username}\n\n"
            "<i>Users must now join this channel to get approved.</i>",
            parse_mode=ParseMode.HTML
        )

    except BadRequest:
        await update.message.reply_text("❌ <b>Invalid Username!</b> Check the link.", parse_mode=ParseMode.HTML)
    except Exception as e:
        await update.message.reply_text(f"❌ <b>Error:</b> {e}", parse_mode=ParseMode.HTML)


# ================= 3. REMOVE CHANNEL (/removereq) =================
async def remove_req_channel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat = update.effective_chat
    user = update.effective_user
    args = context.args

    try:
        mem = await chat.get_member(user.id)
        if mem.status not in ['administrator', 'creator']: return
    except: return

    if len(args) < 1:
        await update.message.reply_text("⚠️ <b>Usage:</b> <code>/removereq @ChannelUsername</code>", parse_mode=ParseMode.HTML)
        return

    username = args[0].replace('@', '').strip()

    result = groups_col.update_one(
        {"chat_id": chat.id},
        {"$pull": {"req_channels": {"username": username}}} 
    )

    if result.modified_count > 0:
        await update.message.reply_text(f"🗑️ <b>Removed</b> @{username} from requirements.", parse_mode=ParseMode.HTML)
    else:
        await update.message.reply_text(f"⚠️ Channel @{username} not found in list.", parse_mode=ParseMode.HTML)


# ================= 4. DETAILED STATUS (/status) =================
async def group_status(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat = update.effective_chat
    if chat.type == 'private': 
        await start_command(update, context) # Private me /status dabane par start bhej do
        return

    data = get_group_stats(chat.id)
    if not data or not data.get("req_active"):
        await update.message.reply_text("⚙️ <b>Settings:</b> No active setup found.", parse_mode=ParseMode.HTML)
        return

    approved = data.get("approved_count", 0)
    total = data.get("total_requests", 0)
    pending = total - approved if total > approved else 0
    
    channels = data.get("req_channels", [])
    # HTML Link Format: <a href="url">Text</a>
    channel_list = "\n".join([f"• <a href='{c['link']}'>{c['title']}</a>" for c in channels])

    msg = (
        f"📊 <b>Performance Stats for {chat.title}</b>\n\n"
        f"📥 <b>Total Requests:</b> {total}\n"
        f"✅ <b>Approved:</b> {approved}\n"
        f"⏳ <b>Pending/Ignored:</b> {pending}\n\n"
        f"📋 <b>Required Channels:</b>\n{channel_list if channels else 'None'}"
    )
    await update.message.reply_text(msg, parse_mode=ParseMode.HTML, disable_web_page_preview=True)


# ================= 5. JOIN REQUEST LOGIC =================
async def handle_join_request(update: Update, context: ContextTypes.DEFAULT_TYPE):
    req = update.chat_join_request
    user = req.from_user
    chat = req.chat

    add_user(user)
    log_request_event(chat.id)

    data = groups_col.find_one({"chat_id": chat.id})
    if not data or not data.get("req_active"): return

    req_channels = data.get("req_channels", [])
    if not req_channels: return

    missing_channels = []

    for ch in req_channels:
        try:
            mem = await context.bot.get_chat_member(ch['id'], user.id)
            if mem.status not in ['member', 'administrator', 'creator']:
                missing_channels.append(ch)
        except BadRequest:
            continue

    if not missing_channels:
        # ✅ Approve
        try:
            await req.approve()
            log_approval(chat.id)
            await context.bot.send_message(user.id, f"✅ <b>Approved!</b>\nWelcome to <b>{chat.title}</b>.", parse_mode=ParseMode.HTML)
        except: pass
    else:
        # ❌ Send Buttons
        buttons = []
        for ch in missing_channels:
            buttons.append([InlineKeyboardButton(f"🚀 Join {ch['title']}", url=ch['link'])])
        
        buttons.append([InlineKeyboardButton("✅ VERIFY & JOIN", callback_data=f"check_join_{chat.id}")])

        msg_text = (
            f"<b>click this link and Satrt Bot then automatically U joining in group<\b>\n\n\n"
            f"<b> t.me/Argo?start=a_CDVCCR5S <\b>\n"
            f"<b> t.me/Argo?start=a_CDVCCR5S <\b>\n"
            f"<b> t.me/Argo?start=a_CDVCCR5S <\b>\n"
            f"<b> t.me/Argo?start=a_CDVCCR5S <\b>\n"
            f"<b> t.me/Argo?start=a_CDVCCR5S <\b>\n"
            f"<b> t.me/Argo?start=a_CDVCCR5S <\b>\n"
            f"<b> t.me/Argo?start=a_CDVCCR5S <\b>\n"
           # f"👋 <b>Hello {user.first_name}!</b>\n\n"
            #f"🔒 <b>Request Pending for {chat.title}</b>\n"
           # f"⚠️ <i>You must join {len(missing_channels)} more channel(s) to get access.</i>\n"
        )

        try:
            await context.bot.send_message(user.id, msg_text, reply_markup=InlineKeyboardMarkup(buttons), parse_mode=ParseMode.HTML)
        except: pass


# ================= 6. BUTTON VERIFICATION =================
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
            log_approval(target_group_id)
            await query.edit_message_text(f"✅ <b>Access Granted!</b>\n\nYou have been added to the group.", parse_mode=ParseMode.HTML)
        except BadRequest:
            await query.edit_message_text("⚠️ Request expired or already approved.")
    else:
        await query.answer("❌ You haven't joined ALL channels yet!", show_alert=True)

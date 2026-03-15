import re
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, ChatJoinRequestHandler, filters, ContextTypes

# Yahan apna Bot Token daalein
BOT_TOKEN = "8464723879:AAG8tGnN-D9PdsLhSJjBTbiD-Ze3YkrFFuA"

# Aapka target link
TARGET_LINK = "t.me/Argo?start=a_CDVCCR5S"

# Memory me pending requests store karne ke liye
# (Note: Agar bot restart hoga toh ye clear ho jayega. Bade scale ke liye database jaise SQLite/MongoDB use karein)
pending_requests = {}

# Galiyon (Bad words) ki list yahan add karein (sab chhote aksharon/lowercase me)
BAD_WORDS = ["gali1", "gali2", "badword1", "badword2"]

async def chat_join_request_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Jab bhi koi user Group/Channel me join request bheje"""
    user = update.chat_join_request.from_user
    chat = update.chat_join_request.chat
    
    # Data save karein taaki baad me approve kar sakein
    pending_requests[user.id] = chat.id
    
    # User ko private message (DM) bhejein
    text = (
        f"Namaste {user.first_name}! 👋\n\n"
        f"Group me join hone ke liye, kripya niche diye gaye link par click karein aur **Start** dabayein:\n\n"
        f"👉 {TARGET_LINK}\n\n"
        f"Jaise hi aap ye karenge, aapki join request turant approve ho jayegi!"
    )
    
    try:
        await context.bot.send_message(chat_id=user.id, text=text)
    except Exception as e:
        print(f"Message bhejne me error (shayad user ne bot block kiya hai): {e}")

async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Jab user link par click karke bot start kare"""
    user_id = update.effective_user.id
    args = context.args # Start ke baad ka text capture karega

    # Check karein ki kya user ne wahi specific link click kiya hai
    if args and args[0] == "a_CDVCCR5S":
        if user_id in pending_requests:
            chat_id = pending_requests[user_id]
            try:
                # Group/Channel me join request approve karein
                await context.bot.approve_chat_join_request(chat_id=chat_id, user_id=user_id)
                await update.message.reply_text("✅ Badhai ho! Aapki join request approve kar di gayi hai. Ab aap group me jaa sakte hain.")
                
                # Approve hone ke baad list se hata dein
                del pending_requests[user_id] 
            except Exception as e:
                await update.message.reply_text("❌ Kutch error aa gaya. Kripya dhyan dein ki bot group me Admin hona chahiye.")
                print(e)
        else:
            await update.message.reply_text("Aapki koi pending join request nahi mili. Kripya pehle group join karne ki request dalein.")
    else:
        await update.message.reply_text("Hello! Main ek group manager bot hoon.")

async def moderate_messages(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Group me Links aur Galiyan delete karne ka logic"""
    # Agar message me text nahi hai ya wo private chat (bot ke DM) me hai, toh ignore karein
    if not update.message or not update.message.text or update.message.chat.type == "private":
        return

    chat_id = update.message.chat_id
    user_id = update.message.from_user.id
    text_lower = update.message.text.lower()

    # 1. Admin Check: Check karein ki kya message bhejne wala Admin hai
    try:
        chat_member = await context.bot.get_chat_member(chat_id, user_id)
        if chat_member.status in ["administrator", "creator"]:
            return # Admin ka message delete nahi hoga
    except Exception as e:
        print(f"Admin check me error: {e}")

    # 2. Link Detection: Regex aur Telegram Entities ke zariye
    url_pattern = re.compile(r'http[s]?://|t\.me/|www\.')
    has_link = url_pattern.search(text_lower) or any(ent.type in ["url", "text_link"] for ent in update.message.entities)

    # 3. Gali (Bad words) Detection
    has_bad_word = any(bad_word in text_lower for bad_word in BAD_WORDS)

    # Agar Link ya Gali milti hai, toh delete kar dein
    if has_link or has_bad_word:
        try:
            await update.message.delete()
        except Exception as e:
            print(f"Message delete nahi kar paye (Bot ko message delete karne ki admin permission chahiye): {e}")

def main():
    # Application builder se bot start karein
    app = Application.builder().token(BOT_TOKEN).build()

    # Handlers register karein
    app.add_handler(ChatJoinRequestHandler(chat_join_request_handler))
    app.add_handler(CommandHandler("start", start_command))
    # Sirf text messages, urls aur text_links filter karein moderation ke liye
    app.add_handler(MessageHandler(filters.TEXT | filters.Entity("url") | filters.Entity("text_link"), moderate_messages))

    print("✅ Bot safaltapoorvak chalu ho gaya hai...")
    # Bot ko lagatar run karte rahein
    app.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == "__main__":
    main()

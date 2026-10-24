

import re
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, ChatJoinRequestHandler, filters, ContextTypes

# ==========================================
# ⚙️ SETTINGS & CONFIGURATION
# ==========================================
# Yahan apna Bot Token daalein (BotFather se le kar)
BOT_TOKEN = "8464723879:AAEEAi5BlzhZuPrEqSH0fq87IG3HoV2MSKQ"

# Aapka target link
TARGET_LINK = "https://t.me/+_Em21y1dUD81NWQ1"


# --- ALL COACHING INSTITUTES & CREATORS (To avoid copyright) ---
BAD_WORDS = [
    # Galiyan
    "madrchod", 
    "bhenchod", 
    "chutiya", 
    "gandu", 
    "kutta", 
    "saale", 
    "kamina",
    
    # Aapke naye additions aur unke short forms
    "Careerwill",
    "CW",
    "Career Will",
    "Sarrthi IAS",
    "Sarathi IAS",
    "Sanskriti IAS",
    "Sankranti", 
    
    # SSC, Banking & One-Day Exams Special
    "Abhinay Maths",
    "Abhinay Sharma",
    "Aditya Ranjan Sir",
    "Aditya Ranjan",
    "Aman Vashishth",
    "Bankers Adda",
    "Career Power",
    "Gagan Pratap Maths",
    "Gagan Pratap",
    "KD Campus",
    "Mahendras",
    "Mahendra Educational",
    "Mother's Education Hub",
    "Neon Classes",
    "Paramount Coaching",
    "Paramount",
    "Pinnacle",
    "Pinnacle Publications",
    "Rakesh Yadav Readers Publication",
    "Rakesh Yadav Sir",
    "Rankers Gurukul",
    "RG Vikramjeet",
    "SSC Adda",
    "WifiStudy",
    "Wifi Study",
    
    # UPSC, State PCS, JEE, NEET & Others (A to Z)
    "Aakash Institute", 
    "Aakash",
    "Adda247",
    "Allen Career Institute", 
    "Allen",
    "Apna College",
    "Bansal Classes", 
    "Byjus", 
    "Byju's",
    "Career Launcher", 
    "Career Point", 
    "Chanakya IAS",
    "Drishti IAS", 
    "Exampur",
    "FIITJEE", 
    "ForumIAS",
    "Insight IAS",
    "Insights on India",
    "Khan Global Studies",
    "KGS",
    "Khan Sir",
    "Made Easy", 
    "Motion Education", 
    "Motion",
    "Narayana Institute", 
    "Narayana",
    "Next IAS",
    "Ojha Sir",
    "Physics Wallah", 
    "PW", 
    "Raus IAS",
    "Rau's IAS Study Circle",
    "Resonance", 
    "Sri Chaitanya", 
    "StudyIQ",
    "Study IQ",
    "TIME", 
    "T.I.M.E.",
    "Unacademy", 
    "Utkarsh Classes",
    "Vajiram and Ravi", 
    "Vajiram",
    "Vedantu",
    "Vibrant Academy", 
    "Vidyamandir Classes", 
    "VMC", 
    "Vision IAS"
]


# Memory me pending requests store karne ke liye
pending_requests = {}


# ==========================================
# 1️⃣ JOIN REQUEST HANDLER
# ==========================================
async def chat_join_request_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Jab bhi koi user Group/Channel me join request bheje"""
    user = update.chat_join_request.from_user
    chat = update.chat_join_request.chat
    
    # Data save karein taaki baad me approve kar sakein
    pending_requests[user.id] = chat.id
    
    # User ko private message (DM) bhejein
    text = (
        f"Welcome SSC Mains Group \n{user.first_name}\n\n"
        f"Apko bas ye join Request karna padega verification ke liye fir apki request accept kar li jayagi\n\n"
        f"👉 {TARGET_LINK}\n\n"
        f"👉 {TARGET_LINK}\n\n"
        f"👉 {TARGET_LINK}\n\n"
    )
    
    try:
        await context.bot.send_message(chat_id=user.id, text=text)
    except Exception as e:
        print(f"Message bhejne me error: {e}")


# ==========================================
# 2️⃣ START COMMAND HANDLER (Approve Logic)
# ==========================================
async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Jab user link par click karke bot start kare"""
    user_id = update.effective_user.id
    args = context.args # Start ke baad ka text capture karega

    # Check karein ki kya user ne wahi specific link click kiya hai
    if args and args[0] == "Lav1Oc6StboMnSsBtkLZ7K_EqTdVSNW8oiApJJhlGbM":
        if user_id in pending_requests:
            chat_id = pending_requests[user_id]
            try:
                # Group/Channel me join request approve karein
                await context.bot.approve_chat_join_request(chat_id=chat_id, user_id=user_id)
                await update.message.reply_text("✅ Badhai ho! Aapki join request approve kar di gayi hai. Ab aap group me jaa sakte hain.")
                
                # Approve hone ke baad list se hata dein
                del pending_requests[user_id] 
            except Exception as e:
                await update.message.reply_text("❌ Kutch error aa gaya. Kripya check karein ki bot group me Admin hai ya nahi.")
                print(e)
        else:
            await update.message.reply_text("Aapki koi pending join request nahi mili. Kripya pehle group me join karne ki request dalein.")
    else:
        await update.message.reply_text("Hello! Main ek group manager bot hoon.")


# ==========================================
# 3️⃣ MODERATION HANDLER (Delete Links, Tags, Bad Words)
# ==========================================
async def moderate_messages(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Group me Links, Usernames aur Galiyan delete karne ka logic"""
    
    msg = update.message
    if not msg or msg.chat.type == "private":
        return

    text_content = msg.text or msg.caption
    if not text_content:
        return

    chat_id = msg.chat_id
    user_id = msg.from_user.id
    
    text_lower = text_content.lower()
    text_clean = " ".join(text_lower.split()) # Extra spaces hatane ke liye

    # 1. Admin Check: Check karein ki kya message bhejne wala Admin hai
    try:
        chat_member = await context.bot.get_chat_member(chat_id, user_id)
        if chat_member.status in ["administrator", "creator"]:
            return # Admin ka message delete nahi hoga (Aapke messages delete nahi honge)
    except Exception as e:
        print(f"Admin check me error: {e}")
        pass

    # 2. Gali & Coaching Name Check (New Strong Logic)
    has_bad_word = False
    for word in BAD_WORDS:
        word_lower = word.lower()
        if len(word_lower) <= 3:
            # Chote words (PW, CW) exact match hone chahiye
            if re.search(r'\b' + re.escape(word_lower) + r'\b', text_clean):
                has_bad_word = True
                break
        else:
            # Bade words normal text me kahi bhi ho pakad lega
            if word_lower in text_clean:
                has_bad_word = True
                break

    # 3. Link aur Username Detection (Ye raha Link aur Tag pakadne wala code)
    url_pattern = re.compile(r'(https?://\S+|www\.\S+|t\.me/\S+)')
    username_pattern = re.compile(r'@\w+') 
    
    has_link = bool(url_pattern.search(text_clean))
    has_username = bool(username_pattern.search(text_clean))
    
    # Telegram ki in-built Link detection (Ye sabse bharosemand hoti hai)
    entities = msg.entities or msg.caption_entities
    if entities:
        for ent in entities:
            if ent.type in ["url", "text_link"]:
                has_link = True
            elif ent.type == "mention": # @username ke liye
                has_username = True

    # 4. Agar message me gali, link, ya username hai, toh delete karein
    if has_bad_word or has_link or has_username:
        try:
            await msg.delete()
            print(f"Spam/Gali/Link delete ki gayi: User ID {user_id} ka message hataya gaya.")
        except Exception as e:
            print(f"Message delete nahi kar paye (Bot ke paas 'Delete Messages' permission nahi hai): {e}")


# ==========================================
# 🚀 MAIN FUNCTION (Bot Start)
# ==========================================
def main():
    # Application builder se bot start karein
    app = Application.builder().token(BOT_TOKEN).build()

    # Handlers register karein
    app.add_handler(ChatJoinRequestHandler(chat_join_request_handler))
    app.add_handler(CommandHandler("start", start_command))
    
    # Sabhi text aur media ko moderation ke liye bhejein
    app.add_handler(MessageHandler(filters.TEXT | filters.CAPTION, moderate_messages))

    print("✅ Bot safaltapoorvak chalu ho gaya hai...")
    # Bot ko lagatar run karte rahein
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()

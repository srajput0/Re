import pytz
import logging
from telegram import Update
from telegram.ext import (
    ApplicationBuilder, 
    CommandHandler, 
    ChatJoinRequestHandler, 
    CallbackQueryHandler,
    Defaults
)

# 🛠 Config
# Aapka Token (Security ke liye ise baad me environment variable me rakhna behtar hai)
BOT_TOKEN = "8464723879:AAHPbDpStVcv20Cu4VTluMGzyS4wqPbRIWw"

# 📂 Import Logic
from join import (
    start_command, 
    add_req_channel,     
    remove_req_channel,  
    group_status,            
    handle_join_request, 
    verify_callback
)
from broadcast import broadcast_command

# Logging Setup (Optional: Error dekhne ke liye accha hai)
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)

def main():
    print("🔥 Bot Starting...")
    
    # --- 🕒 TIMEZONE FIX (Ye zaroori hai v20+ ke liye) ---
    tz = pytz.timezone('Asia/Kolkata')
    defaults = Defaults(tzinfo=tz)
    
    try:
        # Defaults ko yahan add kiya 👇
        app = ApplicationBuilder().token(BOT_TOKEN).defaults(defaults).build()
    except Exception as e:
        print(f"❌ Token Error: {e}")
        return

    # --- 🤖 Commands Handlers ---
    app.add_handler(CommandHandler("start", start_command))          # /start
    app.add_handler(CommandHandler("addreq", add_req_channel))       # /addreq
    app.add_handler(CommandHandler("removereq", remove_req_channel)) # /removereq
    app.add_handler(CommandHandler("status", group_status))          # /status
    
    # 🔥 Broadcast Command
    app.add_handler(CommandHandler("broadcast", broadcast_command))  # /broadcast

    # --- ⚙️ Logic Handlers ---
    app.add_handler(ChatJoinRequestHandler(handle_join_request))     # Request Aayi
    app.add_handler(CallbackQueryHandler(verify_callback, pattern="^check_join_")) # Button Click

    print("✅ Bot is Online & Running!")
    app.run_polling()

if __name__ == '__main__':
    main()

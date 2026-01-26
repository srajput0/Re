
import logging
import pytz  # ✅ Added for Timezone Fix
from telegram import Update
from telegram.ext import (
    ApplicationBuilder, 
    CommandHandler, 
    ChatJoinRequestHandler, 
    CallbackQueryHandler,
    Defaults # ✅ Added to set default settings
)

# 🛠 Config
# ⚠️ WARNING: Replace this with your NEW token from BotFather. 
# Do NOT share this token with anyone.
BOT_TOKEN = "8207099625:AAF6DDZCZziiGUYrcETHiubC3SI4P0IecAs"

# 📂 Import Logic
# (Ensure these files 'join.py' and 'broadcast.py' exist in the same folder)
try:
    from join import (
        start_command, 
        add_req_channel,     
        remove_req_channel,  
        group_status,            
        handle_join_request, 
        verify_callback
    )
    from broadcast import broadcast_command
except ImportError as e:
    print(f"❌ Import Error: {e}")
    print("Make sure 'join.py' and 'broadcast.py' are in the same directory.")
    exit()

# Logging Setup
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)

def main():
    print("🔥 Bot Starting...")
    
    # 👇 FIX: Define Timezone (Asia/Kolkata for India)
    # This fixes the "Only timezones from the pytz library are supported" error
    tz = pytz.timezone('Asia/Kolkata')
    defaults = Defaults(tzinfo=tz)

    try:
        # Build the app with timezone defaults
        app = (
            ApplicationBuilder()
            .token(BOT_TOKEN)
            .defaults(defaults) # Apply the timezone fix
            .build()
        )
    except Exception as e:
        print(f"❌ Error during build: {e}")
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

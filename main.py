
import logging
from telegram import Update
from telegram.ext import (
    ApplicationBuilder, 
    CommandHandler, 
    ChatJoinRequestHandler, 
    CallbackQueryHandler,
    Defaults
)
# 👇 FIX 1: Import ZoneInfo instead of pytz
try:
    from zoneinfo import ZoneInfo
except ImportError:
    # Fallback for Python versions older than 3.9
    from backports.zoneinfo import ZoneInfo

# 🛠 Config
# ⚠️ Replace with your NEW Token
BOT_TOKEN = "8207099625:AAF6DDZCZziiGUYrcETHiubC3SI4P0IecAs"

# 📂 Import Logic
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
    
    # 👇 FIX 2: Use ZoneInfo for the Timezone
    # This satisfies the new library requirements (Asia/Kolkata for India)
    tz = ZoneInfo("Asia/Kolkata")
    defaults = Defaults(tzinfo=tz)

    try:
        app = (
            ApplicationBuilder()
            .token(BOT_TOKEN)
            .defaults(defaults)
            .build()
        )
    except Exception as e:
        print(f"❌ Error during build: {e}")
        # If ZoneInfo fails, try disabling job_queue as a last resort:
        # app = ApplicationBuilder().token(BOT_TOKEN).job_queue(None).build()
        return

    # --- 🤖 Commands Handlers ---
    app.add_handler(CommandHandler("start", start_command))
    app.add_handler(CommandHandler("addreq", add_req_channel))
    app.add_handler(CommandHandler("removereq", remove_req_channel))
    app.add_handler(CommandHandler("status", group_status))
    
    # 🔥 Broadcast Command
    app.add_handler(CommandHandler("broadcast", broadcast_command))

    # --- ⚙️ Logic Handlers ---
    app.add_handler(ChatJoinRequestHandler(handle_join_request))
    app.add_handler(CallbackQueryHandler(verify_callback, pattern="^check_join_"))

    print("✅ Bot is Online & Running!")
    app.run_polling()

if __name__ == '__main__':
    main()

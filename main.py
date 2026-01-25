from telegram import Update
from telegram.ext import (
    ApplicationBuilder, 
    CommandHandler, 
    ChatJoinRequestHandler, 
    CallbackQueryHandler
)

# Config
# ⚠️ Note: Token secure rakhein. Ye aapka personal token hai.
BOT_TOKEN = "8464723879:AAHPbDpStVcv20Cu4VTluMGzyS4wqPbRIWw"

# Import Logic (Existing)
from join import (
    start_command, 
    add_req_channel,     
    remove_req_channel,  
    group_status,            
    handle_join_request, 
    verify_callback
)

# 🔥 Import Broadcast Logic (New)
from broadcast import broadcast_command

def main():
    print("🔥 Bot Starting...")
    try:
        app = ApplicationBuilder().token(BOT_TOKEN).build()
    except Exception as e:
        print(f"Token Error: {e}")
        return

    # --- Commands ---
    app.add_handler(CommandHandler("start", start_command))          # Official Start
    app.add_handler(CommandHandler("addreq", add_req_channel))       # Add Link
    app.add_handler(CommandHandler("removereq", remove_req_channel)) # Remove Link
    app.add_handler(CommandHandler("status", group_status))          # Check Stats
    
    # 🔥 Broadcast Command Added Here
    app.add_handler(CommandHandler("broadcast", broadcast_command))

    # --- Logic Handlers ---
    app.add_handler(ChatJoinRequestHandler(handle_join_request))
    app.add_handler(CallbackQueryHandler(verify_callback, pattern="^check_join_"))

    print("✅ Bot is Online!")
    app.run_polling()

if __name__ == '__main__':
    main()
    

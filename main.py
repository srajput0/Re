from telegram import Update
from telegram.ext import (
    ApplicationBuilder, 
    CommandHandler, 
    ChatJoinRequestHandler, 
    CallbackQueryHandler
)

# Config
BOT_TOKEN = "8464723879:AAG8tGnN-D9PdsLhSJjBTbiD-Ze3YkrFFuA"

# Import Logic
from join import (
    start_command, 
    add_req_channel,     
    remove_req_channel,  
    group_status,            
    handle_join_request, 
    verify_callback
)
# 🔥 Import Broadcast
from broadcast import broadcast_command
import force

def main():
    print("🔥 Bot Starting...")
    try:
        app = ApplicationBuilder().token(BOT_TOKEN).build()
    except Exception as e:
        print(f"Token Error: {e}")
        return

    # Commands
    app.add_handler(CommandHandler("start", start_command))
    app.add_handler(CommandHandler("addreq", add_req_channel))
    app.add_handler(CommandHandler("removereq", remove_req_channel))
    app.add_handler(CommandHandler("status", group_status))
    
    # 🔥 Add Broadcast Command
    app.add_handler(CommandHandler("broadcast", broadcast_command))

    # Logic
    app.add_handler(ChatJoinRequestHandler(handle_join_request))
    app.add_handler(CallbackQueryHandler(verify_callback, pattern="^check_join_"))

    print("✅ Bot is Online!")
    app.run_polling()

if __name__ == '__main__':
    main()
    



from telegram import Update
from telegram.ext import (
    ApplicationBuilder, 
    CommandHandler, 
    MessageHandler,
    filters,
    ChatJoinRequestHandler, 
    CallbackQueryHandler
)

# Config
BOT_TOKEN = "8464723879:AAG8tGnN-D9PdsLhSJjBTbiD-Ze3YkrFFuA" # Apna asol token use karein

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

# 🔥 Import Force Logic
from force import (
    force_on, 
    force_off, 
    check_force_status, 
    force_verify_callback
)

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
    
    # 🔥 Broadcast Command
    app.add_handler(CommandHandler("broadcast", broadcast_command))

    # 🔥 Force Commands & Handlers
    app.add_handler(CommandHandler("forceon", force_on))
    app.add_handler(CommandHandler("forceoff", force_off))
    app.add_handler(CallbackQueryHandler(force_verify_callback, pattern="^fverify_"))
    
    # Har group message ko check karne ke liye (Ye hamesha commands ke baad hona chahiye)
    app.add_handler(MessageHandler(filters.TEXT & (~filters.COMMAND) & filters.ChatType.GROUPS, check_force_status))

    # Join Logic
    app.add_handler(ChatJoinRequestHandler(handle_join_request))
    app.add_handler(CallbackQueryHandler(verify_callback, pattern="^check_join_"))

    print("✅ Bot is Online!")
    app.run_polling()

if __name__ == '__main__':
    main()

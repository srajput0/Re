from telegram import Update
from telegram.ext import (
    ApplicationBuilder, 
    CommandHandler, 
    ChatJoinRequestHandler, 
    CallbackQueryHandler
)

# Config
BOT_TOKEN = "8207099625:AAG1XjDReSog5FHQLAcue2_VzCIJatklw-E"

# Import Logic
from join import (
    add_req_channel,     # New
    remove_req_channel,  # New
    settings,            # New
    handle_join_request, 
    verify_callback
)

def main():
    print("🔥 Bot Starting...")
    app = ApplicationBuilder().token(BOT_TOKEN).build()

    # Commands
    app.add_handler(CommandHandler("addreq", add_req_channel))       # Add Link
    app.add_handler(CommandHandler("removereq", remove_req_channel)) # Remove Link
    app.add_handler(CommandHandler("settings", settings))            # View List

    # Logic
    app.add_handler(ChatJoinRequestHandler(handle_join_request))
    app.add_handler(CallbackQueryHandler(verify_callback, pattern="^check_join_"))

    print("✅ Bot is Online!")
    app.run_polling()

if __name__ == '__main__':
    main()
    

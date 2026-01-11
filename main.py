from telegram import Update
from telegram.ext import (
    ApplicationBuilder, 
    CommandHandler, 
    ChatJoinRequestHandler, 
    CallbackQueryHandler
)

# Config
BOT_TOKEN = "7209032639:AAHnYuXzFPGoXwRh4vXcKqDdZIj_X3SnDUQ"

from join import (
    start_command, 
    set_req_channel, 
    off_req_channel, 
    handle_join_request, 
    verify_callback,
    group_status,   # New
    bot_stats       # New
)

def main():
    print("🔥 Bot Starting...")
    app = ApplicationBuilder().token(BOT_TOKEN).build()

    # Commands
    app.add_handler(CommandHandler("start", start_command))
    app.add_handler(CommandHandler("setreq", set_req_channel))
    app.add_handler(CommandHandler("offreq", off_req_channel))
    
    # Stats Commands 📊
    app.add_handler(CommandHandler("status", group_status)) # Group Admin ke liye
    app.add_handler(CommandHandler("stats", bot_stats))     # Bot Owner ke liye

    # Logic
    app.add_handler(ChatJoinRequestHandler(handle_join_request))
    app.add_handler(CallbackQueryHandler(verify_callback, pattern="^check_join_"))

    print("✅ Bot is Online!")
    app.run_polling()

if __name__ == '__main__':
    main()
  

import asyncio
import time
from telegram import Update
from telegram.ext import ContextTypes
from telegram.error import Forbidden, BadRequest, FloodWait
from database import get_all_users, get_all_groups, delete_user, get_total_users_count

# ⚠️ APNI ADMIN ID YAHAN DALEIN (Warna command work nahi karega)
ADMIN_IDS = [8177972152, 567890123] 

async def broadcast_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    # 1. Check agar Admin hai
    if update.effective_user.id not in ADMIN_IDS:
        return

    # 2. Check agar reply kiya hai
    if not update.message.reply_to_message:
        await update.message.reply_text("❌ **Galat tareeka!**\nKisi photo, video ya text par **Reply** karke `/broadcast` likhein.")
        return

    msg_to_send = update.message.reply_to_message
    status_msg = await update.message.reply_text(f"🚀 **Broadcast Shuru ho raha hai...**\nTotal Users: {get_total_users_count()}")

    # Counters
    success = 0
    blocked = 0
    deleted = 0
    failed = 0
    
    start_time = time.time()
    
    # --- USERS KO BHEJNA ---
    users = get_all_users()
    
    async for user in users:
        user_id = user.get("user_id")
        try:
            # copy_message sabse best method hai (Text, Photo, Video sab support karta hai)
            await msg_to_send.copy(chat_id=user_id)
            success += 1
            
            # ⚡ Telegram limits ke hisab se thoda wait (Smoothness ke liye)
            await asyncio.sleep(0.04) 

        except FloodWait as e:
            # Agar Telegram roke, to utne second ruk kar fir try karein
            print(f"⚠️ FloodWait: Sleeping for {e.value} seconds")
            await asyncio.sleep(e.value + 5)
            try:
                await msg_to_send.copy(chat_id=user_id)
                success += 1
            except:
                failed += 1

        except Forbidden:
            # User ne bot block kiya hai -> DB se delete karo
            delete_user(user_id)
            blocked += 1
            
        except BadRequest:
            # Account delete ho gaya hai -> DB se delete karo
            delete_user(user_id)
            deleted += 1
            
        except Exception as e:
            failed += 1

    # Final Report
    end_time = time.time()
    duration = round(end_time - start_time, 2)
    
    report = (
        f"✅ **Broadcast Complete!**\n\n"
        f"👥 **Total Sent:** {success}\n"
        f"⏱ **Time:** {duration} sec\n"
        f"🚫 **Blocked/Deleted:** {blocked + deleted} (Removed form DB)\n"
        f"❌ **Failed:** {failed}"
    )
    
    await context.bot.edit_message_text(
        chat_id=update.effective_chat.id, 
        message_id=status_msg.message_id, 
        text=report, 
        parse_mode="Markdown"
    )
  

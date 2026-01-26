import asyncio
import time
from telegram import Update
from telegram.ext import ContextTypes
from telegram.error import Forbidden, BadRequest, RetryAfter
from database import get_all_users, get_all_groups, delete_user, get_total_users_count

# 🔒 Sirf ye ID broadcast kar sakti hai
ADMIN_IDS = [8177972152] 

async def broadcast_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    # 1. Admin Check (Security)
    if update.effective_user.id not in ADMIN_IDS:
        return # Agar admin nahi hai to kuch mat karo

    # 2. Reply Check
    if not update.message.reply_to_message:
        await update.message.reply_text("❌ **Galat tareeka!**\nKisi photo/video/text par **Reply** karke `/broadcast` likhein.")
        return

    msg_to_send = update.message.reply_to_message
    
    # Status Message
    status_msg = await update.message.reply_text(f"🚀 **Broadcast Shuru...**\nTotal Database Users: {get_total_users_count()}")

    success = 0
    blocked = 0
    deleted = 0
    failed = 0
    
    start_time = time.time()
    
    # --- BROADCAST LOOP ---
    users = get_all_users()
    
    async for user in users:
        user_id = user.get("user_id")
        try:
            # Message Copy karein (Safe & Fast)
            await msg_to_send.copy(chat_id=user_id)
            success += 1
            await asyncio.sleep(0.04) # Safe speed (25 msg/sec)

        except RetryAfter as e:
            # Telegram bole "Ruko", to hum rukenge
            wait_time = e.retry_after + 5
            print(f"⚠️ Flood Limit: Sleeping for {wait_time} seconds...")
            await asyncio.sleep(wait_time)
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
            # User account deleted -> DB se delete karo
            delete_user(user_id)
            deleted += 1
            
        except Exception:
            failed += 1

    # --- FINAL REPORT ---
    end_time = time.time()
    duration = round(end_time - start_time, 2)
    
    report = (
        f"✅ **Broadcast Complete!**\n\n"
        f"👥 **Success:** {success}\n"
        f"⏱ **Time:** {duration} sec\n"
        f"🗑 **Cleaned (Block/Deleted):** {blocked + deleted}\n"
        f"❌ **Failed:** {failed}"
    )
    
    await context.bot.edit_message_text(
        chat_id=update.effective_chat.id, 
        message_id=status_msg.message_id, 
        text=report, 
        parse_mode="Markdown"
    )
    

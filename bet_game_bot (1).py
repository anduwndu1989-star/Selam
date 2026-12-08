"""
Telegram dice game bot (virtual coins only - no real money).

Setup:
  pip install "python-telegram-bot>=20"
  export BOT_TOKEN="token from @BotFather"
  python bet_game_bot.py
"""
import asyncio
import json
import os
import time

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import (Application, CallbackQueryHandler, CommandHandler,
                          ContextTypes)

TOKEN = os.environ["BOT_TOKEN"]
DB_FILE = "users.json"
START_COINS = 1000
DAILY_BONUS = 200
MIN_BET = 10

db = json.load(open(DB_FILE)) if os.path.exists(DB_FILE) else {}


def save():
    with open(DB_FILE, "w") as f:
        json.dump(db, f)


def user(uid: int) -> dict:
    return db.setdefault(str(uid), {"coins": START_COINS, "last_daily": 0, "wins": 0, "losses": 0})


async def start(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    u = user(update.effective_user.id)
    save()
    await update.message.reply_text(
        f"🎲 እንኳን ደህና መጡ!\nየመጀመሪያ ሳንቲም: {u['coins']} 🪙\n\n"
        "/bet <መጠን> - ውርርድ ጀምር\n/balance - ቀሪ ሂሳብ\n/daily - ዕለታዊ ጉርሻ\n/top - ምርጥ ተጫዋቾች"
    )


async def balance(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    u = user(update.effective_user.id)
    await update.message.reply_text(f"🪙 {u['coins']}\n✅ አሸንፈዋል: {u['wins']}  ❌ ተሸንፈዋል: {u['losses']}")


async def daily(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    u = user(update.effective_user.id)
    if time.time() - u["last_daily"] < 86400:
        await update.message.reply_text("⏳ ዕለታዊ ጉርሻ አስቀድመው ወስደዋል። ነገ ይመለሱ።")
        return
    u["coins"] += DAILY_BONUS
    u["last_daily"] = time.time()
    save()
    await update.message.reply_text(f"🎁 +{DAILY_BONUS} 🪙 አግኝተዋል!")


async def bet(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    u = user(update.effective_user.id)
    try:
        amount = int(ctx.args[0])
    except (IndexError, ValueError):
        await update.message.reply_text("አጠቃቀም: /bet 100")
        return
    if amount < MIN_BET or amount > u["coins"]:
        await update.message.reply_text(f"መጠኑ ከ{MIN_BET} እስከ {u['coins']} መሆን አለበት።")
        return
    kb = InlineKeyboardMarkup([[
        InlineKeyboardButton("⬇️ ዝቅተኛ (1-3)", callback_data=f"bet:low:{amount}"),
        InlineKeyboardButton("⬆️ ከፍተኛ (4-6)", callback_data=f"bet:high:{amount}"),
    ]])
    await update.message.reply_text(f"💰 ውርርድ: {amount} 🪙\nይምረጡ፦", reply_markup=kb)


async def on_choice(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    _, choice, amt = q.data.split(":")
    amount = int(amt)
    u = user(q.from_user.id)
    if amount > u["coins"]:
        await q.edit_message_text("❌ በቂ ሳንቲም የለም።")
        return
    await q.edit_message_text("🎲 ዳይስ እየተወረወረ ነው...")
    dice = await ctx.bot.send_dice(q.message.chat_id, emoji="🎲")
    await asyncio.sleep(4)  # wait for the animation to finish
    value = dice.dice.value
    won = (value <= 3) == (choice == "low")
    if won:
        u["coins"] += amount
        u["wins"] += 1
        text = f"🎉 {value} መጣ! አሸንፈዋል +{amount} 🪙"
    else:
        u["coins"] -= amount
        u["losses"] += 1
        text = f"😢 {value} መጣ። ተሸንፈዋል -{amount} 🪙"
    save()
    await ctx.bot.send_message(q.message.chat_id, f"{text}\nቀሪ: {u['coins']} 🪙")


async def top(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    best = sorted(db.items(), key=lambda kv: kv[1]["coins"], reverse=True)[:10]
    lines = [f"{i+1}. ተጫዋች …{uid[-4:]} — {d['coins']} 🪙" for i, (uid, d) in enumerate(best)]
    await update.message.reply_text("🏆 ምርጥ 10\n" + "\n".join(lines))


def main():
    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("balance", balance))
    app.add_handler(CommandHandler("daily", daily))
    app.add_handler(CommandHandler("bet", bet))
    app.add_handler(CommandHandler("top", top))
    app.add_handler(CallbackQueryHandler(on_choice, pattern="^bet:"))
    app.run_polling()


if __name__ == "__main__":
    main()

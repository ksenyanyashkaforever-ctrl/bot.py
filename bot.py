`python
import telebot, random, json, os, time
from telebot import types

TOKEN = os.environ.get("TOKEN", "9117726873:AAH4grPTiOM6MycchhyV88yGRBNloSb7LSQ")
ADMIN_ID = 8282908950
DATA = "data.json"
START_BAL = 1000
DAILY = 500

bot = telebot.TeleBot(TOKEN)

def load():
    if not os.path.exists(DATA):
        return {}
    with open(DATA) as f:
        return json.load(f)

def save(d):
    with open(DATA, "w") as f:
        json.dump(d, f)

def bal(uid):
    return load().get(str(uid), {}).get("bal", START_BAL)

def set_bal(uid, v):
    d = load()
    d.setdefault(str(uid), {})["bal"] = v
    save(d)

def get_user(uid, name="Player"):
    d = load()
    u = d.setdefault(str(uid), {"bal": START_BAL, "last_daily": 0, "name": name})
    if name != "Player":
        u["name"] = name
    d[str(uid)] = u
    save(d)
    return u

def menu():
    kb = types.ReplyKeyboardMarkup(resize_keyboard=True)
    kb.row("🎰 Слоты", "🎲 Кубик")
    kb.row("💰 Баланс", "🎁 Daily")
    kb.row("🏆 Топ")
    return kb

@bot.message_handler(commands=["start"])
def start(m):
    get_user(m.from_user.id, m.from_user.first_name or "Player")
    bot.send_message(m.chat.id,
        "🎰 Добро пожаловать в виртуальное казино!\n"
        "Только фишки, реальные деньги не принимаются.\n\n"
        "Команды: Слоты, Кубик, Баланс, Daily, Топ",
        reply_markup=menu())

@bot.message_handler(commands=["give"])
def give(m):
    if m.from_user.id != ADMIN_ID:
        return
    try:
        _, uid, amt = m.text.split()
        uid, amt = int(uid), int(amt)
    except:
        bot.send_message(m.chat.id, "Формат: /give <id> <сумма>")
        return
    set_bal(uid, bal(uid) + amt)
    bot.send_message(m.chat.id, f"Выдал {amt} игроку {uid}. Баланс: {bal(uid)}")

@bot.message_handler(commands=["take"])
def take(m):
    if m.from_user.id != ADMIN_ID:
        return
    try:
        _, uid, amt = m.text.split()
        uid, amt = int(uid), int(amt)
    except:
        bot.send_message(m.chat.id, "Формат: /take <id> <сумма>")
        return
    set_bal(uid, max(0, bal(uid) - amt))
    bot.send_message(m.chat.id, f"Списал {amt} у {uid}. Баланс: {bal(uid)}")

@bot.message_handler(func=lambda m: m.text == "💰 Баланс")
def balance(m):
    bot.send_message(m.chat.id, f"💰 Твой баланс: {bal(m.from_user.id)} фишек")

@bot.message_handler(func=lambda m: m.text == "🎁 Daily")
def daily(m):
    u = get_user(m.from_user.id, m.from_user.first_name or "Player")
    now = time.time()
    if now - u.get("last_daily", 0) < 86400:
        left = int(86400 - (now - u["last_daily"]))
        bot.send_message(m.chat.id, f"⏳ Уже брал. Жди {left//3600}ч {(left%3600)//60}м")
        return
    u["bal"] += DAILY
    u["last_daily"] = now
    d = load(); d[str(m.from_user.id)] = u; save(d)
    bot.send_message(m.chat.id, f"🎁 +{DAILY} фишек! Баланс: {u['bal']}")

@bot.message_handler(func=lambda m: m.text == "🎰 Слоты")
def slots(m):
    uid = m.from_user.id
    b = bal(uid)
    if b < 100:
        bot.send_message(m.chat.id, "❌ Нужно минимум 100 фишек")
        return
    bet = 100
    reels = [random.choice(["🍒","🍋","🔔","💎","7️⃣"]) for _ in range(3)]
    line = " | ".join(reels)
    win = 0
    if reels[0] == reels[1] == reels[2]:
        win = bet * 10 if reels[0] == "7️⃣" else bet * 5
    elif reels[0] == reels[1] or reels[1] == reels[2]:
        win = bet * 2
    b = b - bet + win
    set_bal(uid, b)
    res = f"🎰 {line}\n" + (f"💵 Выигрыш +{win}\n" if win else "Проигрыш\n") + f"💰 Баланс: {b}"
    bot.send_message(m.chat.id, res) @bot.message_handler(func=lambda m: m.text == "🎲 Кубик")
def dice(m):
    uid = m.from_user.id
    b = bal(uid)
    if b < 100:
        bot.send_message(m.chat.id, "❌ Нужно минимум 100 фишек")
        return
    bot.send_dice(m.chat.id, emoji="🎲")
    user_roll = random.randint(1, 6)

bot_roll = random.randint(1, 6)
    if user_roll > bot_roll:
        b += 100; r = "Победа +100"
    elif user_roll < bot_roll:
        b -= 100; r = "Проигрыш -100"
    else:
        r = "Ничья"
    set_bal(uid, b)
    bot.send_message(m.chat.id, f"Ты: {user_roll} | Бот: {bot_roll}\n{r}\n💰 Баланс: {b}")

@bot.message_handler(func=lambda m: m.text == "🏆 Топ")
def top(m):
    d = load()
    top10 = sorted(d.items(), key=lambda x: x[1].get("bal",0), reverse=True)[:10]
    if not top10:
        bot.send_message(m.chat.id, "Пока пусто")
        return
    txt = "🏆 Топ игроков:\n" + "\n".join(
        f"{i+1}. {v.get('name','Player')} — {v.get('bal',0)}"
        for i,(uid,v) in enumerate(top10))
    bot.send_message(m.chat.id, txt)

while True:
    try:
        bot.polling(none_stop=True, timeout=60)
    except Exception as e:
        print("reconnect:", e)
        time.sleep(5)
`

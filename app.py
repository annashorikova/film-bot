import telebot
import random
import json
import os
import threading
from flask import Flask

# ========== НАСТРОЙКИ ==========
# Токен бота — потом добавим через переменную окружения
TOKEN = os.environ.get("TELEGRAM_TOKEN")
if not TOKEN:
    print("ОШИБКА: переменная окружения TELEGRAM_TOKEN не установлена!")
    exit(1)

bot = telebot.TeleBot(TOKEN)
DATA_FILE = "films.json"

# ========== ФЛЕСК-СЕРВЕР ДЛЯ RENDER ==========
app = Flask(__name__)

@app.route('/')
def index():
    return "Бот для выбора фильмов работает!"

@app.route('/health')
def health():
    return "OK", 200

# ========== РАБОТА С ДАННЫМИ ==========
def load_films():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    else:
        return {
            "available": [
                "Брестская крепость",
                "Ne zha",
                "Начало",
                "Бойцовский клуб",
                "Облачно, возможны осадки в виде фрикаделек",
		"Всё, везде и сразу"
            ],
            "watched": []
        }

def save_films(data):
    with open(DATA_FILE, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

films_data = load_films()

# ========== КОМАНДЫ БОТА ==========
@bot.message_handler(commands=['start', 'help'])
def send_welcome(message):
    bot.reply_to(message,
        "🎬 *Бот для выбора фильмов*\n\n"
        "/film — выбрать случайный фильм\n"
        "/add \\\"название\\\" — добавить фильм\n"
        "/remove \\\"название\\\" — удалить фильм\n"
        "/list — показать все фильмы\n"
        "/watched — показать просмотренные\n"
        "/reset — сбросить историю",
        parse_mode='MarkdownV2')

@bot.message_handler(commands=['film'])
def get_random_film(message):
    if not films_data["available"]:
        bot.reply_to(message, "😔 Список фильмов пуст! Добавьте через /add или /reset")
        return
    chosen = random.choice(films_data["available"])
    films_data["available"].remove(chosen)
    films_data["watched"].append(chosen)
    save_films(films_data)
    bot.reply_to(message, f"🍿 Сегодня смотрим: *{chosen}*", parse_mode='MarkdownV2')

@bot.message_handler(commands=['add'])
def add_film(message):
    name = message.text.replace('/add', '').strip()
    if not name:
        bot.reply_to(message, "❌ Пример: `/add Начало`", parse_mode='MarkdownV2')
        return
    if name in films_data["available"]:
        bot.reply_to(message, f"⚠️ '{name}' уже есть в списке")
        return
    films_data["available"].append(name)
    save_films(films_data)
    bot.reply_to(message, f"✅ {name} добавлен")

@bot.message_handler(commands=['remove'])
def remove_film(message):
    name = message.text.replace('/remove', '').strip()
    if not name:
        bot.reply_to(message, "❌ Пример: `/remove Начало`", parse_mode='MarkdownV2')
        return
    if name in films_data["available"]:
        films_data["available"].remove(name)
        save_films(films_data)
        bot.reply_to(message, f"🗑 {name} удалён")
    elif name in films_data["watched"]:
        films_data["watched"].remove(name)
        save_films(films_data)
        bot.reply_to(message, f"🗑 {name} удалён из просмотренных")
    else:
        bot.reply_to(message, f"❌ '{name}' не найден")

@bot.message_handler(commands=['list'])
def show_list(message):
    if not films_data["available"]:
        bot.reply_to(message, "📭 Список пуст")
        return
    items = "\n".join([f"{i+1}. {f}" for i, f in enumerate(films_data["available"])])
    bot.reply_to(message, f"🎬 *Осталось:*\n{items}", parse_mode='MarkdownV2')

@bot.message_handler(commands=['watched'])
def show_watched(message):
    if not films_data["watched"]:
        bot.reply_to(message, "📭 Вы ещё ничего не смотрели")
        return
    items = "\n".join([f"{i+1}. {f}" for i, f in enumerate(films_data["watched"])])
    bot.reply_to(message, f"✅ *Просмотрено:*\n{items}", parse_mode='MarkdownV2')

@bot.message_handler(commands=['reset'])
def reset(message):
    all_films = films_data["available"] + films_data["watched"]
    if not all_films:
        bot.reply_to(message, "📭 Список пуст")
        return
    films_data["available"] = all_films
    films_data["watched"] = []
    save_films(films_data)
    bot.reply_to(message, f"🔄 Сброшено! {len(all_films)} фильмов снова доступны")

# ========== ЗАПУСК ==========
def run_bot():
    """Запускает бота в отдельном потоке"""
    print("Бот запущен...")
    bot.infinity_polling()

if __name__ == "__main__":
    # Запускаем бота в фоновом потоке
    bot_thread = threading.Thread(target=run_bot)
    bot_thread.start()
    
    # Запускаем Flask-сервер (он нужен Render, чтобы не падать)
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
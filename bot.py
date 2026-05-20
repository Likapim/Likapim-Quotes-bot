import random
import datetime
import os
import re
import requests
import sqlite3
from abc import ABC, abstractmethod
from telegram import Update
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, filters, ContextTypes
from dotenv import load_dotenv

load_dotenv()

TOKEN = os.getenv("TELEGRAM_TOKEN")
WEATHER_API_KEY = os.getenv("WEATHER_API_KEY")

if not TOKEN or not WEATHER_API_KEY:
    raise ValueError("Missing TELEGRAM_TOKEN or WEATHER_API_KEY in .env file")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))


class BaseService(ABC):
    @abstractmethod
    def get_info(self) -> str:
        pass

    def __str__(self):
        return self.get_info()


class Quote:
    def __init__(self, text: str):
        self.__text = text.strip()

    @property
    def text(self):
        return self.__text

    @property
    def length(self):
        return len(self.__text)

    def contains(self, keyword: str) -> bool:
        return keyword.lower() in self.__text.lower()

    def __str__(self):
        return self.__text


class QuoteManager(BaseService):
    def __init__(self, filepath: str):
        self._filepath = filepath
        self._quotes: list[Quote] = []
        self._load()

    def _load(self):
        if not os.path.exists(self._filepath):
            self._quotes = [Quote("Life is beautiful.")]
            return
        with open(self._filepath, "r", encoding="utf-8") as f:
            self._quotes = [Quote(line) for line in f if line.strip()]

    def get_info(self) -> str:
        return f"QuoteManager: {len(self._quotes)} quotes loaded"

    def random(self) -> Quote:
        return random.choice(self._quotes)

    def linear_search(self, keyword: str) -> list[Quote]:
        result = []
        for quote in self._quotes:
            if quote.contains(keyword):
                result.append(quote)
        return result

    def sort_by_length(self) -> list[Quote]:
        return sorted(self._quotes, key=lambda q: q.length)

    def sort_alphabetically(self) -> list[Quote]:
        return sorted(self._quotes, key=lambda q: q.text.lower())

    def regex_search(self, pattern: str) -> list[Quote]:
        try:
            compiled = re.compile(pattern, re.IGNORECASE)
            return [q for q in self._quotes if compiled.search(q.text)]
        except re.error:
            return []

    @staticmethod
    def extract_hashtags(text: str) -> list[str]:
        return re.findall(r"#\w+", text)


class WeatherService(BaseService):
    BASE_URL = "https://api.openweathermap.org/data/2.5/weather"

    def __init__(self, api_key: str):
        self.__api_key = api_key

    def get_info(self) -> str:
        return "WeatherService: OpenWeather API Integration"

    @staticmethod
    def validate_city(city: str) -> bool:
        return bool(re.match(r"^[a-zA-Zа-яА-ЯёЁ\s\-]+$", city.strip()))

    def fetch(self, city: str) -> str:
        if not self.validate_city(city):
            return "Error: Invalid city name format."

        params = {
            "q": city,
            "appid": self.__api_key,
            "units": "metric",
            "lang": "en"
        }

        try:
            response = requests.get(self.BASE_URL, params=params, timeout=5)

            if response.status_code == 401:
                return "Error: Authentication failed. Invalid API key."
            if response.status_code == 404:
                return f"Error: City '{city}' not found."
            if response.status_code != 200:
                return f"Error: Server responded with status code {response.status_code}"

            data = response.json()
            name        = data.get("name", city)
            temp        = data["main"]["temp"]
            feels_like  = data["main"]["feels_like"]
            humidity    = data["main"]["humidity"]
            description = data["weather"][0]["description"].capitalize()
            wind_speed  = data["wind"]["speed"]
            clouds      = data["clouds"]["all"]

            return (
                f"City: {name}\n"
                f"Temperature: {temp:.1f}°C (Feels like: {feels_like:.1f}°C)\n"
                f"Humidity: {humidity}%\n"
                f"Wind Speed: {wind_speed} m/s\n"
                f"Cloudiness: {clouds}%\n"
                f"Conditions: {description}"
            )

        except requests.exceptions.ConnectionError:
            return "Error: Failed to establish a network connection."
        except requests.exceptions.Timeout:
            return "Error: The request timed out."
        except requests.exceptions.RequestException as e:
            return f"Error: An unexpected network error occurred: {e}"
        except (KeyError, ValueError):
            return "Error: Failed to parse response data from the server."


class LogService(BaseService):
    def __init__(self, filepath: str):
        self._filepath = filepath

    def get_info(self) -> str:
        return f"LogService: {self._filepath}"

    def save(self, user: str, command: str, response: str):
        with open(self._filepath, "a", encoding="utf-8") as f:
            time = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            f.write(f"[{time}] User ({user}): {command}\n")
            f.write(f"[{time}] System Response:\n{response}\n\n")


class DatabaseService(BaseService):
    def __init__(self, filepath: str):
        self._filepath = filepath
        self._init_db()

    def get_info(self) -> str:
        return f"DatabaseService: {self._filepath}"

    def _init_db(self):
        with sqlite3.connect(self._filepath) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    user_id INTEGER PRIMARY KEY,
                    username TEXT,
                    first_name TEXT,
                    first_seen TEXT,
                    command_count INTEGER DEFAULT 0
                )
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER,
                    command TEXT,
                    response TEXT,
                    timestamp TEXT
                )
            """)
            conn.commit()

    def save_user(self, user_id: int, username: str, first_name: str):
        with sqlite3.connect(self._filepath) as conn:
            conn.execute("""
                INSERT OR IGNORE INTO users (user_id, username, first_name, first_seen)
                VALUES (?, ?, ?, ?)
            """, (user_id, username, first_name, datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
            conn.execute("""
                UPDATE users SET command_count = command_count + 1 WHERE user_id = ?
            """, (user_id,))
            conn.commit()

    def save_message(self, user_id: int, command: str, response: str):
        with sqlite3.connect(self._filepath) as conn:
            conn.execute("""
                INSERT INTO messages (user_id, command, response, timestamp)
                VALUES (?, ?, ?, ?)
            """, (user_id, command, response, datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
            conn.commit()

    def get_user_stats(self, user_id: int) -> str:
        with sqlite3.connect(self._filepath) as conn:
            row = conn.execute("""
                SELECT first_name, first_seen, command_count FROM users WHERE user_id = ?
            """, (user_id,)).fetchone()
            if not row:
                return "Statistical data is currently unavailable."
            return (
                f"User Profile Statistics:\n"
                f"First Name: {row[0]}\n"
                f"Registration Date: {row[1]}\n"
                f"Total Executed Commands: {row[2]}"
            )

    def clear_user_messages(self, user_id: int):
        with sqlite3.connect(self._filepath) as conn:
            conn.execute("DELETE FROM messages WHERE user_id = ?", (user_id,))
            conn.commit()


quote_manager = QuoteManager(os.path.join(BASE_DIR, "quotes.txt"))
weather_service = WeatherService(WEATHER_API_KEY)
log_service = LogService(os.path.join(BASE_DIR, "chat_log.txt"))
db_service = DatabaseService(os.path.join(BASE_DIR, "database.db"))


# --- Command Handlers ---

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.message.from_user
    db_service.save_user(user.id, user.username, user.first_name)
    response = (
        f"Welcome, {user.first_name}. You have initialized LikapimQuotes bot.\n"
        "The system supports 12 standardized system commands listed below:\n\n"
        "Text Data Processing:\n"
        "/quote - Retrieve a pseudo-random quotation from the database.\n"
        "/search <keyword/#hashtag> - Execute linear or regular expression data search.\n"
        "/sort <length/alpha> - Sort index alphabetically or by string length.\n"
        "/top - Display top 3 longest text blocks.\n\n"
        "External Meteorological API Integration:\n"
        "/weather <city_name> - Request current weather data.\n"
        "/random_city - Request current weather data for a randomized city.\n\n"
        "User Analytics and System Operations:\n"
        "/stats - View individual interaction metrics.\n"
        "/clear - Purge personal interaction history from the relational database.\n"
        "/db_info - Inspect structural module status (Polymorphism verification).\n\n"
        "Documentation:\n"
        "/about - Project background and architectural details.\n"
        "/help - Display this documentation index."
    )
    await update.message.reply_text(response)
    log_service.save(user.first_name, "/start", response)
    db_service.save_message(user.id, "/start", response)


async def help_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.message.from_user
    db_service.save_user(user.id, user.username, user.first_name)
    response = (
        "System Command Reference Index:\n\n"
        "/quote - Request a randomized quotation.\n"
        "/search <keyword> - Substring matching across text entries.\n"
        "/search #<hashtag> - Regular expression search boundary processing.\n"
        "/sort length - Ascending string length sorting algorithm.\n"
        "/sort alpha - Alphabetical ordering operation.\n"
        "/top - Display top 3 longest text records.\n"
        "/weather <city> - API lookup for real-time meteorological conditions.\n"
        "/random_city - Automated API lookup for a randomized urban area.\n"
        "/stats - Display accumulated user interaction counts.\n"
        "/clear - Wipe user log metrics from the database repository.\n"
        "/db_info - System configuration status overview.\n"
        "/about - Information regarding application development specifications."
    )
    await update.message.reply_text(response)
    log_service.save(user.first_name, "/help", response)
    db_service.save_message(user.id, "/help", response)


async def quote_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.message.from_user
    db_service.save_user(user.id, user.username, user.first_name)
    q = quote_manager.random()
    response = str(q)
    await update.message.reply_text(response)
    log_service.save(user.first_name, "/quote", response)
    db_service.save_message(user.id, "/quote", response)


async def search_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.message.from_user
    db_service.save_user(user.id, user.username, user.first_name)

    if not context.args:
        await update.message.reply_text("Syntax specification error. Correct usage: /search <word> or /search #hashtag")
        return

    query = " ".join(context.args)
    hashtags = QuoteManager.extract_hashtags(query)

    if hashtags:
        keyword = hashtags[0].lstrip("#")
        results = quote_manager.regex_search(rf"\b{keyword}\b")
        header = f"Regular Expression Search results for {hashtags[0]}:"
    else:
        results = quote_manager.linear_search(query)
        header = f"Linear Search results for '{query}':"

    if not results:
        response = f"{header}\n\nZero matching records found."
    else:
        top = results[:3]
        response = header + "\n\n" + "\n\n".join(str(q) for q in top)
        if len(results) > 3:
            response += f"\n\nAdditional records remaining: {len(results) - 3}"

    await update.message.reply_text(response)
    log_service.save(user.first_name, f"/search {query}", response)
    db_service.save_message(user.id, f"/search {query}", response)


async def sort_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.message.from_user
    db_service.save_user(user.id, user.username, user.first_name)

    mode = context.args[0].lower() if context.args else ""

    if mode == "length":
        sorted_quotes = quote_manager.sort_by_length()
        header = "Dataset sorted by string length (ascending):"
    elif mode == "alpha":
        sorted_quotes = quote_manager.sort_alphabetically()
        header = "Dataset sorted alphabetically:"
    else:
        await update.message.reply_text("Syntax error. Correct options: /sort length or /sort alpha")
        return

    top = sorted_quotes[:3]
    response = header + "\n\n" + "\n\n".join(str(q) for q in top)
    await update.message.reply_text(response)
    log_service.save(user.first_name, f"/sort {mode}", response)
    db_service.save_message(user.id, f"/sort {mode}", response)


async def weather_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.message.from_user
    db_service.save_user(user.id, user.username, user.first_name)

    if not context.args:
        await update.message.reply_text("Syntax specification error. Correct usage: /weather <city>")
        return

    city = " ".join(context.args)
    response = weather_service.fetch(city)
    await update.message.reply_text(response)
    log_service.save(user.first_name, f"/weather {city}", response)
    db_service.save_message(user.id, f"/weather {city}", response)


async def stats_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.message.from_user
    db_service.save_user(user.id, user.username, user.first_name)
    response = db_service.get_user_stats(user.id)
    await update.message.reply_text(response)
    log_service.save(user.first_name, "/stats", response)
    db_service.save_message(user.id, "/stats", response)


async def about_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.message.from_user
    db_service.save_user(user.id, user.username, user.first_name)
    response = (
        "LikapimQuotes bot System Information\n"
        "Developed as a final practical examination project for the 'Python Programming' academic course.\n\n"
        "The application demonstrates unified structural class design based on object-oriented programming concepts, "
        "asynchronous scheduling paradigms, regular expression query processing, external REST API interactions, "
        "and structured persistent logging inside an SQLite relational storage framework."
    )
    await update.message.reply_text(response)
    log_service.save(user.first_name, "/about", response)
    db_service.save_message(user.id, "/about", response)


async def top_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.message.from_user
    db_service.save_user(user.id, user.username, user.first_name)
    
    sorted_quotes = quote_manager.sort_by_length()
    top = sorted_quotes[-3:]
    top.reverse()
    
    header = "Top 3 Longest Database Quotation Records:"
    response = header + "\n\n" + "\n\n".join(f"- {str(q)}" for q in top)
    
    await update.message.reply_text(response)
    log_service.save(user.first_name, "/top", response)
    db_service.save_message(user.id, "/top", response)


async def clear_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.message.from_user
    db_service.save_user(user.id, user.username, user.first_name)
    
    db_service.clear_user_messages(user.id)
    response = "Operation completed. User-specific transaction history records successfully purged from the repository."
    
    await update.message.reply_text(response)
    log_service.save(user.first_name, "/clear", response)
    db_service.save_message(user.id, "/clear", response)


async def db_info_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.message.from_user
    db_service.save_user(user.id, user.username, user.first_name)
    
    services = [quote_manager, weather_service, log_service, db_service]
    response = "Subsystem Initialization and Runtime Verification Metrics:\n\n"
    for s in services:
        response += f"Status code verified: {s.get_info()}\n"
        
    await update.message.reply_text(response)
    log_service.save(user.first_name, "/db_info", response)
    db_service.save_message(user.id, "/db_info", response)


async def random_city_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.message.from_user
    db_service.save_user(user.id, user.username, user.first_name)
    
    cities = ["Almaty", "Astana", "Tokyo", "London", "New York", "Paris", "Rome", "Sydney"]
    city = random.choice(cities)
    
    weather_data = weather_service.fetch(city)
    response = f"Randomized City Selection Processing ({city}):\n\n{weather_data}"
    
    await update.message.reply_text(response)
    log_service.save(user.first_name, "/random_city", response)
    db_service.save_message(user.id, "/random_city", response)


async def unknown(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.message.from_user
    db_service.save_user(user.id, user.username, user.first_name)
    response = "Invalid input sequence. Execute /help to review valid system commands."
    await update.message.reply_text(response)
    log_service.save(user.first_name, update.message.text, response)
    db_service.save_message(user.id, update.message.text, response)


# --- Application Lifecycle Control ---

app = ApplicationBuilder().token(TOKEN).build()

app.add_handler(CommandHandler("start",   start))
app.add_handler(CommandHandler("help",    help_cmd))
app.add_handler(CommandHandler("quote",   quote_cmd))
app.add_handler(CommandHandler("search",  search_cmd))
app.add_handler(CommandHandler("sort",    sort_cmd))
app.add_handler(CommandHandler("weather", weather_cmd))
app.add_handler(CommandHandler("stats",   stats_cmd))

app.add_handler(CommandHandler("about",       about_cmd))
app.add_handler(CommandHandler("top",         top_cmd))
app.add_handler(CommandHandler("clear",       clear_cmd))
app.add_handler(CommandHandler("db_info",     db_info_cmd))
app.add_handler(CommandHandler("random_city", random_city_cmd))

app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, unknown))

print("Bot runtime execution initialized.")
app.run_polling()
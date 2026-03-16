<div align="center">

# 🚀 **Telegram Application Bot** 🚀

**Telegram bot for collecting applications** — authorization, admin panel, application management, adding manager-administrators, full control over managers' work.

🌐 **Available languages:** 🇷🇺 Russian · 🇬🇧 English

</div>

## 📦 Dependencies (requirements.txt)

| **Package** | **Version** | **Purpose** |
|-------------|-------------|-------------|
| **aiogram** | `3.20.0` | 🎭 Telegram Bot Framework |
| **asyncpg** | `0.30.0` | 🐘 PostgreSQL driver |
| **SQLAlchemy** | `2.0.41` | 🔗 ORM / Database |
| **aiohttp** | `3.11.18` | 🌐 Async HTTP client |
| **pydantic** | `2.11.7` | ✅ Data validation |
| **python-dotenv** | `1.1.0` | ⚙️ .env loader |

**Install all:** `pip install -r requirements.txt`

### Requirements
- Python >= 3.9
- PostgreSQL >= 13
- Docker >= 20 (optional)

---

## 🐳 Quick Start with Docker (recommended)

```bash
git clone https://github.com/RuslanKirillov/telegram_application_bot
cd telegram_application_bot

cp .env.example .env
nano .env  # Fill in your settings

docker build -t my-app .
docker run -d --network host --env-file .env my-app
```

---

## 🚀 Quick Start without Docker

```bash
git clone https://github.com/RuslanKirillov/telegram_application_bot
cd telegram_application_bot

cp .env.example .env
nano .env  # Fill in your settings

python3 -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

pip install -r requirements.txt
python main.py
```

---

## ⚙️ Configuration (.env)

```env
BOT_TOKEN=your_bot_token
ADMIN_IDS=123456789
MAIN_ADMIN_ID=123456789

DB_NAME=your_db
DB_USER=your_user
DB_PASS=your_password
DB_HOST=your_db_host
DB_PORT=5432
```

> No inline comments in `.env` — values must be clean (no `# comment` after the value).

---

## 🌐 Multilanguage

On first `/start` the bot asks the user to choose a language:

```
Выберите язык / Choose language:
[🇷🇺 Русский]  [🇬🇧 English]
```

The choice is saved per user. Language can be changed anytime with the `/language` command.

Language files are stored in `language/ru.json` and `language/en.json`.

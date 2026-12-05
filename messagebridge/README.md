# MessageBridge: Smart Contact & Feedback System

A Flask web app where visitors send messages through a contact form. Each message is validated, saved to the database, forwarded to your Telegram bot, and shown in a secure admin dashboard with search, filters, CSV export and Chart.js analytics.

## Features
- Landing page: hero, contact/feedback form (6 categories), about, features, FAQ, footer, dark/light mode, toasts, loading spinner, character counter.
- Client- and server-side validation, duplicate-submission protection, honeypot spam trap, rate limiting.
- Telegram alerts via the Bot API. The message is **saved first**; if Telegram fails the status is `failed` and you can retry from the dashboard.
- Admin dashboard: totals, today, unread, delivery status, 4 charts, search, filter by category/status/delivery/date, pagination, mark read/unread/resolved, delete with confirmation, CSV export, retry failed notifications, unread badge.
- Custom 404/500 pages, empty states, responsive sidebar.
- 26 automated tests (no real Telegram token needed).

## Tech
Python 3.10+, Flask, SQLAlchemy (SQLite, upgradeable to MySQL/Postgres), Flask-Migrate, Flask-WTF (CSRF), Flask-Limiter, requests, Gunicorn, Chart.js, plain HTML/CSS/JS.

## Structure
```
app/
  __init__.py        app factory + error handlers
  config.py          environment-based config
  extensions.py      db, csrf, limiter, migrate
  models.py          Admin, Message
  cli.py             flask init-db / create-admin
  routes/            public.py, auth.py, admin.py
  services/          messages.py (validation, filters, stats, CSV), telegram.py
  templates/ static/
tests/               pytest suite (Telegram mocked)
wsgi.py  run.py  Procfile  requirements.txt  .env.example
```

## Install
```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env             # Windows: copy .env.example .env
```

## Create the Telegram bot
1. In Telegram open **@BotFather** and send `/newbot`. Choose a name and username. Copy the token it gives you.
2. Open a chat with your new bot and press **Start** (send any message). Bots cannot message you until you do this.
3. Get your chat ID: open `https://api.telegram.org/bot<YOUR_TOKEN>/getUpdates` in a browser and find `"chat":{"id":123456789,...}`. Or message **@userinfobot**.
4. Put both values in `.env`:
   ```
   TELEGRAM_BOT_TOKEN=123456:ABC...
   TELEGRAM_CHAT_ID=123456789
   ```
Set a long random `SECRET_KEY` too: `python -c "import secrets; print(secrets.token_hex(32))"`.

## Initialise the database and create the admin
```bash
flask --app run init-db
flask --app run create-admin      # prompts for username and password (min 8 chars)
```
Using migrations instead: `flask --app run db init && flask --app run db migrate -m "initial" && flask --app run db upgrade`.

## Run
```bash
flask --app run run --debug       # or: python run.py
```
- Site: http://127.0.0.1:5000
- Admin: http://127.0.0.1:5000/admin/login

## Tests
```bash
python -m pytest
```

## Troubleshooting
| Problem | Fix |
|---|---|
| Messages show Telegram **failed: Telegram is not configured** | Fill `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID` in `.env`, restart, then press **Retry**. |
| `chat not found` | You haven't pressed Start in the bot chat, or the chat ID is wrong. |
| `Unauthorized` | Token is wrong or was revoked in BotFather. |
| "Session expired" on submit | Refresh the page (CSRF token expired). |
| "Too many attempts" | Rate limit hit; wait a minute. |
| Can't log in | Run `flask --app run create-admin` again to reset the password. |

## Deployment (Render / Railway / Heroku-style)
1. Push to GitHub (`.env` is git-ignored).
2. Create a Python web service. Build: `pip install -r requirements.txt`. Start: the `Procfile` runs `gunicorn wsgi:app`.
3. Set environment variables: `SECRET_KEY`, `FLASK_ENV=production`, `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`, `DATABASE_URL`.
4. **Database persistence:** most hosts have an ephemeral filesystem, so SQLite data is lost on redeploy. Use the host's managed Postgres (`DATABASE_URL` is picked up automatically) or MySQL (`pip install pymysql`, `mysql+pymysql://user:pass@host/db`). Tables are created on startup by `wsgi.py`.
5. Create the admin once from the host shell: `flask --app run create-admin`.
6. For multiple workers, set `RATELIMIT_STORAGE_URI` to a Redis URL so limits are shared.

## Security notes
Passwords are hashed (Werkzeug), CSRF on all forms and the JSON API, SQLAlchemy parameterised queries, Jinja auto-escaping plus HTML-escaping for Telegram, CSV formula-injection guard, HttpOnly/SameSite (and Secure in production) cookies, bot token only on the server and never logged.

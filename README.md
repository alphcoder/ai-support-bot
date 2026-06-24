![Preview](preview.png)

# 🤖 AI Support Bot

Telegram-бот технической поддержки на **aiogram 3.x** + **OpenAI GPT-4o** с логированием через **n8n**.

Бот отвечает на вопросы пользователей с помощью AI, сохраняет контекст диалога и отправляет уведомления команде через n8n → Slack + Google Sheets.

## Архитектура

```
┌──────────────┐     ┌──────────────┐     ┌──────────────┐
│   Telegram   │────▶│   Aiogram    │────▶│  OpenAI API  │
│   Клиент     │◀────│   Bot        │◀────│  GPT-4o      │
└──────────────┘     └──────┬───────┘     └──────────────┘
                            │
                     ┌──────▼───────┐
                     │   SQLite     │
                     │   (история)  │
                     └──────────────┘
                            │
                     ┌──────▼───────┐     ┌──────────────┐
                     │  n8n Webhook │────▶│ Slack / G.   │
                     │              │     │ Sheets       │
                     └──────────────┘     └──────────────┘
```

## Функционал

- **AI-ответы** — GPT-4o генерирует ответы с учётом контекста диалога (до 10 последних сообщений)
- **FAQ-меню** — inline-кнопки с частыми вопросами (часы работы, оплата, доставка)
- **Оценка ответов** — пользователь ставит 👍/👎, статистика сохраняется в БД
- **n8n-интеграция** — каждый вопрос/ответ летит на webhook → Slack-уведомление + лог в Google Sheets
- **Команды**: `/start`, `/clear` (очистить историю), `/stats` (статистика)

## Стек

| Компонент | Технология |
|-----------|------------|
| Бот | Python 3.12, aiogram 3.15 |
| AI | OpenAI API (GPT-4o-mini) |
| БД | SQLite |
| Автоматизация | n8n (webhook → Slack + Google Sheets) |
| Деплой | Docker, docker-compose |

## Быстрый старт

```bash
# 1. Клонировать
git clone https://github.com/your-username/ai-support-bot.git
cd ai-support-bot

# 2. Настроить
cp .env.example .env
# Заполнить BOT_TOKEN, OPENAI_API_KEY, N8N_WEBHOOK_URL

# 3. Запустить
docker compose up -d

# Или без Docker:
pip install -r requirements.txt
python -m app.bot
```

## n8n Workflow

Готовый workflow находится в [`n8n-workflow.json`](n8n-workflow.json) — импортируйте его в n8n.

**Схема workflow:**

```
Webhook (POST) → Filter Empty → Slack #support-logs
                               → Google Sheets (лог)
```

Webhook принимает JSON:
```json
{
  "user_id": 123456,
  "username": "john_doe",
  "question": "Как оплатить заказ?",
  "answer": "Мы принимаем карты и СБП..."
}
```

## Структура проекта

```
ai-support-bot/
├── app/
│   ├── bot.py          # Основной файл бота (хендлеры, роутер)
│   ├── ai_engine.py    # Интеграция с OpenAI + n8n webhook
│   └── db.py           # SQLite: история, рейтинги, статистика
├── docker-compose.yml  # Бот + n8n в контейнерах
├── Dockerfile
├── n8n-workflow.json   # Готовый n8n сценарий
├── requirements.txt
└── .env.example
```

## Лицензия

MIT

# 🤖 Telegram-бот ТОО «ЭнергоСервис»

**Дипломная работа:** Проектирование и разработка системы Telegram-бота  
для автоматизации информационных услуг энергосервисной компании  
**Стек:** Python 3.11 · Aiogram 3 · MySQL

---

## 📁 Структура проекта

```
energobot/
├── main.py          ← точка входа, запуск бота
├── config.py        ← конфигурация, тарифы, константы
├── database.py      ← слой работы с MySQL (aiomysql)
├── handlers.py      ← все обработчики (FSM + callbacks)
├── keyboards.py     ← все клавиатуры (InlineKeyboard)
├── schema.sql       ← SQL-схема базы данных
├── requirements.txt ← зависимости Python
└── energobot.log    ← лог (создаётся автоматически)
```

---

## ⚙️ УСТАНОВКА ШАГ ЗА ШАГОМ

### Шаг 1. Создайте Telegram-бота
1. Откройте Telegram → найдите **@BotFather**
2. Отправьте `/newbot`
3. Задайте название: `ЭнергоСервис`
4. Username: `energoservice_vkz_bot` (или любой свободный)
5. Скопируйте токен — выглядит как: `7123456789:AAF_abc...`

### Шаг 2. Узнайте ваш Telegram ID
1. Найдите **@userinfobot** в Telegram
2. Нажмите Start → он покажет ваш ID (число вроде `987654321`)

### Шаг 3. Настройте MySQL
```sql
-- В MySQL Workbench или консоли MySQL:
CREATE DATABASE energoservice_bot CHARACTER SET utf8mb4;
-- Затем выполните файл schema.sql
SOURCE /путь/к/schema.sql;
```

### Шаг 4. Настройте config.py
```python
BOT_TOKEN = "7123456789:AAF_ваш_токен"
ADMIN_IDS = [987654321]         # ← ваш Telegram ID
DB_PASSWORD = "ваш_пароль_mysql"
```

### Шаг 5. Установите зависимости
```bash
# Рекомендуется виртуальное окружение:
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # Linux / Mac

pip install -r requirements.txt
```

### Шаг 6. Запустите бота
```bash
python main.py
```

В консоли появится:
```
✅ База данных MySQL подключена
✅ Бот @energoservice_vkz_bot запущен
🚀 Запуск polling...
```

### Шаг 7. Откройте бота в Telegram
Найдите бота по username → нажмите **/start**

---

## 📋 Функциональность бота

| Раздел | Описание | Сохранение в БД |
|--------|----------|----------------|
| 📊 Показания счётчика | Передача показаний электро/газ/вода | `meter_readings` |
| 💰 Тарифы | Актуальные тарифы 2025 г. | — |
| 🔢 Калькулятор | Расчёт стоимости потребления | `consumption` |
| 📋 Подать заявку | 5 типов заявок + уведомление админу | `applications` |
| ❓ FAQ | 6 вопросов с развёрнутыми ответами | — |
| 📞 Контакты | Адрес, телефоны, режим работы | — |
| 💬 Обратная связь | Отзывы с оценкой ⭐ | `feedbacks` |
| 👤 Личный кабинет | История заявок, показаний, лицевой счёт | `users` |
| 🔔 Уведомления | Входящие сообщения от компании | `notifications` |
| 🔧 Админ-панель | Статистика, рассылка (/admin) | — |

---

## 🗄️ Схема базы данных

```
users ──────────────┬── meter_readings
      │             ├── applications
      │             ├── consumption
      │             ├── feedbacks
      │             └── notifications
```

### Таблица `users`
| Поле | Тип | Описание |
|------|-----|----------|
| id | BIGINT PK | Telegram User ID |
| username | VARCHAR(64) | @username |
| full_name | VARCHAR(128) | Имя пользователя |
| phone | VARCHAR(32) | Контактный телефон |
| account_num | VARCHAR(20) | Лицевой счёт |
| registered_at | DATETIME | Дата регистрации |

### Таблица `meter_readings`
| Поле | Тип | Описание |
|------|-----|----------|
| id | INT PK | Номер записи |
| user_id | BIGINT FK | Пользователь |
| meter_type | VARCHAR | Тип счётчика |
| value | DECIMAL | Показание |
| status | ENUM | pending/accepted/rejected |

### Таблица `applications`
| Поле | Тип | Описание |
|------|-----|----------|
| id | INT PK | Номер заявки |
| app_type | VARCHAR | Тип обращения |
| description | TEXT | Описание проблемы |
| status | ENUM | new/in_progress/completed |

---

## 📡 Команды бота

| Команда | Действие |
|---------|----------|
| `/start` | Главное меню |
| `/help` | Справка |
| `/tariffs` | Тарифы |
| `/contacts` | Контакты |
| `/admin` | Панель администратора |
| `/cancel` | Отменить текущее действие |

---

## 🔧 Архитектура системы

```
Пользователь (Telegram)
       │
       ▼
  Aiogram 3 (Bot API)
       │
  ┌────┴─────────────────┐
  │    Dispatcher (FSM)  │
  │    Router            │
  └────┬────────┬────────┘
       │        │
  handlers.py  keyboards.py
       │
  database.py (aiomysql)
       │
  ┌────┴────┐
  │  MySQL  │
  └─────────┘
```

---

## ⚠️ Требования к системе

- Python 3.10+
- MySQL Server 8.0+
- Доступ к интернету (Telegram API)

---

## 🚀 Деплой на сервер (для постоянной работы)

**Вариант 1 — Railway (бесплатно):**
1. Зарегистрируйтесь на railway.app
2. Создайте новый проект → Deploy from GitHub
3. Добавьте переменные окружения (BOT_TOKEN, DB_*)
4. Добавьте плагин MySQL

**Вариант 2 — systemd (Linux VPS):**
```ini
[Unit]
Description=EnergoService Bot
After=network.target

[Service]
WorkingDirectory=/opt/energobot
ExecStart=/opt/energobot/venv/bin/python main.py
Restart=always

[Install]
WantedBy=multi-user.target
```
```bash
systemctl enable energobot
systemctl start energobot
```

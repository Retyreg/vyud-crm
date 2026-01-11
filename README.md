# 💼 VYUD CRM - Standalone Application

Система управления лидами для экспертов и фрилансеров.

## 🚀 Быстрый старт

### 1. Клонировать репозиторий
```bash
cd /var/www
git clone https://github.com/Retyreg/vyud-ai.git vyud_crm_app
cd vyud_crm_app
```

### 2. Создать виртуальное окружение
```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 3. Настроить secrets
```bash
cp .streamlit/secrets.toml.template .streamlit/secrets.toml
nano .streamlit/secrets.toml
# Заполни SUPABASE_URL и SUPABASE_KEY
```

### 4. Запустить приложение
```bash
# Development
streamlit run app.py --server.port 8502

# Production (в фоне)
nohup venv/bin/streamlit run app.py --server.port 8502 --server.address 0.0.0.0 > crm.log 2>&1 &
```

## 📊 Структура проекта

```
vyud_crm_app/
├── app.py                    # Главное приложение
├── requirements.txt          # Зависимости
├── .streamlit/
│   └── secrets.toml         # Секреты (не в Git)
├── .gitignore
└── README.md
```

## 🔧 Управление процессом

### Проверить статус
```bash
ps aux | grep "streamlit.*8502"
```

### Просмотр логов
```bash
tail -f crm.log
```

### Рестарт
```bash
pkill -f "streamlit.*8502"
nohup venv/bin/streamlit run app.py --server.port 8502 --server.address 0.0.0.0 > crm.log 2>&1 &
```

## 🌐 URL

- **Production:** https://crm.vyud.online
- **Local:** http://localhost:8502

## 📝 База данных

SQL схема для Supabase находится в репозитории: `schema_standalone.sql`

Применить в Supabase SQL Editor перед первым запуском.

## 💰 Тарифные планы

- **Trial:** 10 лидов, 7 дней бесплатно
- **Solo CRM:** ₽990/мес, 100 лидов
- **Team CRM:** ₽2990/мес, 1000 лидов, 5 пользователей

## 🔒 Безопасность

- Пароли хешируются SHA-256
- Row Level Security (RLS) в базе данных
- HTTPS через SSL сертификат

## 📧 Поддержка

Email: support@vyud.tech

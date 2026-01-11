#!/bin/bash
# VYUD CRM - Quick Deploy Script

echo "🚀 VYUD CRM Deployment Script"
echo "=============================="

# 1. Проверка виртуального окружения
if [ ! -d "venv" ]; then
    echo "📦 Creating virtual environment..."
    python3 -m venv venv
fi

# 2. Активация venv и установка зависимостей
echo "📥 Installing dependencies..."
source venv/bin/activate
pip install -r requirements.txt

# 3. Проверка secrets.toml
if [ ! -f ".streamlit/secrets.toml" ]; then
    echo "⚠️  WARNING: .streamlit/secrets.toml not found!"
    echo "Please create it from .streamlit/secrets.toml.template"
    exit 1
fi

# 4. Остановка старого процесса
echo "🛑 Stopping old process..."
pkill -f "streamlit.*8502" || true
sleep 2

# 5. Запуск нового процесса
echo "▶️  Starting CRM..."
nohup venv/bin/streamlit run app.py --server.port 8502 --server.address 0.0.0.0 > crm.log 2>&1 &

# 6. Проверка
sleep 3
if ps aux | grep -v grep | grep "streamlit.*8502" > /dev/null; then
    echo "✅ CRM started successfully!"
    echo "📊 Access at: http://localhost:8502"
    echo "📝 Logs: tail -f crm.log"
else
    echo "❌ Failed to start CRM"
    echo "Check logs: tail crm.log"
    exit 1
fi

#!/usr/bin/env python3
"""
Скрипт для локального запуска backend с live reload
"""
import os
import sys
import subprocess
from pathlib import Path

def main():
    # Устанавливаем переменную окружения для загрузки .env файла
    os.environ["MODE"] = "dev"
    
    # Переходим в папку backend
    backend_dir = Path(__file__).parent
    os.chdir(backend_dir)
    
    print("🚀 Запуск backend в локальном режиме с live reload...")
    print("📁 Рабочая директория:", os.getcwd())
    print("🔧 MODE=dev (загружаем .env файл)")
    print("🔄 Live reload включен")
    print("🌐 Сервер будет доступен на http://localhost:8000")
    print("⏹️  Для остановки нажмите Ctrl+C")
    print("-" * 50)
    
    try:
        # Запускаем uvicorn с live reload
        subprocess.run([
            sys.executable, "-m", "uvicorn", 
            "main:app", 
            "--reload", 
            "--host", "localhost", 
            "--port", "8000"
        ])
    except KeyboardInterrupt:
        print("\n👋 Сервер остановлен")

if __name__ == "__main__":
    main() 
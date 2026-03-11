@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo Запуск Telegram бота Шот...
echo ------------------------------
python shot_bot.py
pause

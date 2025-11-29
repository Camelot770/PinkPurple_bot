#!/bin/bash

# Скрипт установки бота Pink Purple на Ubuntu/Debian сервер
# Запускать от root: sudo bash install.sh

echo "🧋 Установка бота Pink Purple..."

# Обновляем систему
apt update && apt upgrade -y

# Устанавливаем Python
apt install python3 python3-pip -y

# Устанавливаем зависимости бота
pip3 install aiogram --break-system-packages

# Копируем сервис systemd
cp pinkpurple.service /etc/systemd/system/

# Перезагружаем systemd
systemctl daemon-reload

# Включаем автозапуск
systemctl enable pinkpurple

# Запускаем бота
systemctl start pinkpurple

echo ""
echo "✅ Бот установлен и запущен!"
echo ""
echo "Полезные команды:"
echo "  systemctl status pinkpurple  - статус бота"
echo "  systemctl restart pinkpurple - перезапустить"
echo "  systemctl stop pinkpurple    - остановить"
echo "  journalctl -u pinkpurple -f  - смотреть логи"
echo ""

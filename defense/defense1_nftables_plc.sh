#!/bin/bash
# defense1_nftables_plc.sh — Ниво 1: nftables защита на Modbus порт 502
# Дипломна работа: "Симулиране и анализ на кибератаки срещу ICS/SCADA системи"
#
# БЕЗОПАСНО: правилата са само в памет (flush при рестарт).
# За постоянни: sudo nft list ruleset > /etc/nftables.conf + sudo systemctl enable nftables
#
# Разрешени източници на порт 502:
#   127.0.0.1       — bridge (modbus_bridge.py на същия Pi)
#   192.168.10.20   — легитимният SCADA сървър
#   (всичко останало се БЛОКИРА и логва)
#
# Стартиране: sudo bash defense1_nftables_plc.sh
# Премахване: sudo nft flush ruleset

set -e

PLC_IFACE="eth0"          # мрежовият интерфейс на RPi 4
SCADA_IP="192.168.10.20"  # единственият разрешен Modbus клиент
MODBUS_PORT="502"

echo "[*] Прилагам nftables правила на RPi 4 (PLC)..."

# Изчисти предишни правила
nft flush ruleset

# Основна таблица
nft add table inet filter
nft add chain inet filter input  '{ type filter hook input  priority 0; policy accept; }'
nft add chain inet filter output '{ type filter hook output priority 0; policy accept; }'

# --- Правило 1: РАЗРЕШИ localhost → 502 (bridge на същия Pi) ---
nft add rule inet filter input \
  ip saddr 127.0.0.1 tcp dport $MODBUS_PORT accept \
  comment '"Modbus: bridge (localhost)"'

# --- Правило 2: РАЗРЕШИ само SCADA (.20) → 502 ---
nft add rule inet filter input \
  ip saddr $SCADA_IP tcp dport $MODBUS_PORT accept \
  comment '"Modbus: SCADA server"'

# --- Правило 3: ЛОГВАЙ и БЛОКИРАЙ всеки друг → 502 ---
# (логването е ключово — ще видиш атакуващия в journalctl)
nft add rule inet filter input \
  tcp dport $MODBUS_PORT \
  log prefix '"[ICS-BLOCK] Unauthorized Modbus: "' level warn \
  drop \
  comment '"Modbus: block unauthorized sources"'

# --- Правило 4: Rate limit защита срещу SYN flood на порт 8080 (OpenPLC уеб) ---
# Позволява 30 нови връзки/секунда — легитимен трафик минава, flood се блокира
nft add rule inet filter input \
  tcp dport 8080 ct state new \
  limit rate 30/second \
  accept \
  comment '"OpenPLC web: rate limit 30/s"'

nft add rule inet filter input \
  tcp dport 8080 ct state new \
  log prefix '"[ICS-BLOCK] Web flood: "' level warn \
  drop \
  comment '"OpenPLC web: drop flood"'

# --- Правило 5: РАЗРЕШИ всичко останало (SSH, ICMP, established) ---
nft add rule inet filter input ct state established,related accept
nft add rule inet filter input iif lo accept
nft add rule inet filter input ip protocol icmp accept

echo ""
echo "[+] Правилата са активни. Текуща конфигурация:"
echo "================================================"
nft list ruleset
echo "================================================"
echo ""
echo "[!] ВАЖНО: Тествай SCADA и bridge преди да продължиш!"
echo "    1. SCADA Watch List → стойностите се обновяват ли?"
echo "    2. python3 modbus_bridge.py → печата ли level=/temp=?"
echo "    3. Атакуващ: python3 attack3_write.py → трябва да БЛОКИРА"
echo ""
echo "[*] Логове на блокирания трафик: sudo journalctl -k -f | grep ICS-BLOCK"
echo "[*] За премахване на правилата:  sudo nft flush ruleset"

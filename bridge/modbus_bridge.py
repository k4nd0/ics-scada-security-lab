#!/usr/bin/env python3
"""
modbus_bridge.py — кибер-физически Modbus bridge за лабораторния ICS стенд.
Дипломна работа: "Симулиране и анализ на кибератаки срещу ICS/SCADA системи".

Работи на RPi 4 (192.168.10.10) заедно с OpenPLC Runtime.

Поток на данните:
  HC-SR04  -> tank_level      -> holding register 0 (%QW0)   [запис в OpenPLC]
  DHT22    -> temperature x10 -> holding register 1 (%QW1)   [запис в OpenPLC]
  DHT22    -> humidity x10    -> holding register 2 (%QW2)   [запис в OpenPLC]
  OpenPLC  -> pump_relay       <- coil 0 (%QX0.0)  -> реле  GPIO17
  OpenPLC  -> green_led        <- coil 1 (%QX0.1)  -> зелен LED GPIO22
  OpenPLC  -> red_led          <- coil 2 (%QX0.2)  -> червен LED GPIO10

ВАЖНО: температурата и влажността се пазят като (стойност x 10) в цял 16-битов
регистър — стандартна практика за дробни стойности в Modbus. Значи 55.0 C -> 550.
PLC логиката и SCADA алармите сравняват спрямо x10 (напр. temperature > 550).

Предпоставки:
  - OpenPLC hardware layer = 'Blank' (за да не заема GPIO — bridge-ът ги владее)
  - pip install pymodbus --break-system-packages         (версия 3.x)
  - pip install adafruit-circuitpython-dht --break-system-packages
  - библиотеки: RPi.GPIO, board, adafruit_dht

Стартиране:  sudo python3 modbus_bridge.py
"""

import time
import statistics
import RPi.GPIO as GPIO
import board
import adafruit_dht
from pymodbus.client import ModbusTcpClient   # pymodbus 3.x (за 2.x: slave= -> unit=)

# ==================== Конфигурация ====================
OPENPLC_HOST = "127.0.0.1"   # bridge-ът е на същия Pi като OpenPLC
OPENPLC_PORT = 502
UNIT_ID      = 1             # ако не идват данни, пробвай 0

# Holding registers (bridge пише -> OpenPLC чете)
HR_TANK_LEVEL  = 0   # %QW0  ниво 0..100 %
HR_TEMPERATURE = 1   # %QW1  температура x10 (напр. 234 = 23.4 C)
HR_HUMIDITY    = 2   # %QW2  влажност x10

# Coils (OpenPLC пише -> bridge чете и кара физическите изходи)
COIL_PUMP  = 0   # %QX0.0 -> реле
COIL_GREEN = 1   # %QX0.1 -> зелен LED
COIL_RED   = 2   # %QX0.2 -> червен LED

# --- GPIO пинове (BCM) — реален хардуер на стенда ---
TRIG      = 23   # HC-SR04 TRIG  (Pin 16)
ECHO      = 27   # HC-SR04 ECHO  (Pin 13, през делител 1k+2.2k)
RELAY     = 17   # реле IN       (Pin 11)
GREEN_LED = 22   # зелен LED     (Pin 15, +220 ohm)
RED_LED   = 10   # червен LED    (Pin 19, +220 ohm)
# DHT22 DATA = board.D4 (BCM4, Pin 7) — управлява се от adafruit_dht

RELAY_ACTIVE_LOW = True   # повечето релейни модули са active-low

# Калибровка ниво: далеч = празно, близо = пълно (реален ултразвуков level сензор)
TANK_EMPTY_CM = 40.0   # -> 0 %
TANK_FULL_CM  = 4.0    # -> 100 %

POLL_SEC = 1.0
# =====================================================

GPIO.setmode(GPIO.BCM)
GPIO.setwarnings(False)
GPIO.setup(TRIG, GPIO.OUT)
GPIO.setup(ECHO, GPIO.IN)
GPIO.setup(RELAY, GPIO.OUT)
GPIO.setup(GREEN_LED, GPIO.OUT)
GPIO.setup(RED_LED, GPIO.OUT)
GPIO.output(TRIG, False)
GPIO.output(RELAY, GPIO.HIGH if RELAY_ACTIVE_LOW else GPIO.LOW)  # старт: изключено
GPIO.output(GREEN_LED, GPIO.LOW)
GPIO.output(RED_LED, GPIO.LOW)

dht = adafruit_dht.DHT22(board.D4)


def read_distance_once(timeout=0.06):
    GPIO.output(TRIG, True)
    time.sleep(0.00001)
    GPIO.output(TRIG, False)
    t0 = time.time()
    while GPIO.input(ECHO) == 0:
        if time.time() - t0 > timeout:
            return None
    start = time.time()
    t0 = time.time()
    while GPIO.input(ECHO) == 1:
        if time.time() - t0 > timeout:
            return None
    end = time.time()
    return (end - start) * 34300 / 2


def read_distance():
    """Медиана от 5 замера, отхвърля спайкове (> 400 cm)."""
    samples = []
    for _ in range(5):
        d = read_distance_once()
        if d is not None and 1 < d < 400:
            samples.append(d)
        time.sleep(0.02)
    return statistics.median(samples) if samples else None


def distance_to_level(dist_cm):
    span = TANK_EMPTY_CM - TANK_FULL_CM
    level = (TANK_EMPTY_CM - dist_cm) / span * 100.0
    return max(0, min(100, int(round(level))))


def read_dht():
    """Връща (temp_x10, hum_x10) или (None, None) при неуспех."""
    try:
        t = dht.temperature
        h = dht.humidity
        t10 = int(round(t * 10)) if t is not None else None
        h10 = int(round(h * 10)) if h is not None else None
        return t10, h10
    except Exception:
        return None, None   # DHT22 дава единични грешки — пропускаме цикъла


def to_reg(value):
    """16-битов регистър, two's complement за отрицателни (signed)."""
    return value & 0xFFFF


def drive(pin, on, active_low=False):
    if active_low:
        GPIO.output(pin, GPIO.LOW if on else GPIO.HIGH)
    else:
        GPIO.output(pin, GPIO.HIGH if on else GPIO.LOW)


def main():
    client = ModbusTcpClient(OPENPLC_HOST, port=OPENPLC_PORT)
    if not client.connect():
        print(f"Не мога да се свържа с OpenPLC на {OPENPLC_HOST}:{OPENPLC_PORT}")
        return
    print("Bridge стартиран. Ctrl+C за изход.")

    last_level, last_temp, last_hum = 50, 250, 500   # temp/hum вече са x10
    try:
        while True:
            # --- сензори -> holding registers ---
            dist = read_distance()
            if dist is not None:
                last_level = distance_to_level(dist)

            t10, h10 = read_dht()
            if t10 is not None:
                last_temp = t10
            if h10 is not None:
                last_hum = h10

            client.write_register(HR_TANK_LEVEL,  to_reg(last_level), slave=UNIT_ID)
            client.write_register(HR_TEMPERATURE, to_reg(last_temp),  slave=UNIT_ID)
            client.write_register(HR_HUMIDITY,    to_reg(last_hum),   slave=UNIT_ID)

            # --- coils -> физически изходи (един read за 3 съседни coil-а) ---
            rr = client.read_coils(COIL_PUMP, count=3, slave=UNIT_ID)
            pump_on = green_on = red_on = None
            if not rr.isError():
                pump_on, green_on, red_on = rr.bits[0], rr.bits[1], rr.bits[2]
                drive(RELAY, pump_on, active_low=RELAY_ACTIVE_LOW)
                drive(GREEN_LED, green_on)   # LED-ите са active-high
                drive(RED_LED, red_on)

            print(f"level={last_level:3d}%  temp={last_temp/10:4.1f}C  "
                  f"hum={last_hum/10:4.1f}%  pump={pump_on} green={green_on} red={red_on}")
            time.sleep(POLL_SEC)
    except KeyboardInterrupt:
        print("\nСпряно.")
    finally:
        client.close()
        GPIO.cleanup()


if __name__ == "__main__":
    main()

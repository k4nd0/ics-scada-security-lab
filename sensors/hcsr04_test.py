#!/usr/bin/env python3
"""
HC-SR04 диагностика за Raspberry Pi 4B
Свързване:  TRIG -> GPIO23 (pin 16),  ECHO -> GPIO27 (pin 13, през делител 1k/2.2k)
Пусни с:    sudo python3 hcsr04_test.py
"""

import RPi.GPIO as GPIO
import time

TRIG = 23   # BCM (pin 16)
ECHO = 27   # BCM (pin 13)

GPIO.setmode(GPIO.BCM)
GPIO.setwarnings(False)
GPIO.setup(TRIG, GPIO.OUT)
GPIO.setup(ECHO, GPIO.IN)

GPIO.output(TRIG, False)
time.sleep(0.3)


def measure(timeout=0.06):
    """Един замер. Връща разстояние в cm или код за грешка."""
    GPIO.output(TRIG, True)
    time.sleep(0.00001)          # 10 µs импулс
    GPIO.output(TRIG, False)

    t0 = time.time()
    while GPIO.input(ECHO) == 0:  # чакаме фронта нагоре
        if time.time() - t0 > timeout:
            return "NO_RISE"
    start = time.time()

    t0 = time.time()
    while GPIO.input(ECHO) == 1:  # чакаме фронта надолу
        if time.time() - t0 > timeout:
            return "STUCK_HIGH"
    end = time.time()

    return (end - start) * 34300 / 2


try:
    # --- ТЕСТ 1: покойно състояние на ECHO ---
    idle = GPIO.input(ECHO)
    print(f"[ТЕСТ 1] ECHO в покой (очаквано 0): {idle}")
    if idle == 1:
        print("  ⚠ ECHO стои HIGH без тригер → долният резистор (2.2k) не е към")
        print("    маса, ECHO е късо към 5V, или входът виси. Провери j11 → − релса.")

    # --- ТЕСТ 2: замер ---
    print("[ТЕСТ 2] Пробен замер...")
    r = measure()
    if r == "NO_RISE":
        print("  ✗ ECHO не тръгна HIGH →")
        print("    • няма 5V на VCC, ИЛИ")
        print("    • TRIG не стига до сензора, ИЛИ")
        print("    • ECHO/делителят прекъснат, ИЛИ")
        print("    • няма ОБЩА МАСА сензор ↔ Pi")
    elif r == "STUCK_HIGH":
        print("  ✗ ECHO заседна HIGH → делителят чете ~5V, или няма отражение")
    else:
        print(f"  ✓ Разстояние: {r:.1f} cm")
        print()
        print("[НЕПРЕКЪСНАТ РЕЖИМ] Помахай с ръка пред сензора. Ctrl+C за изход.")
        while True:
            d = measure()
            if isinstance(d, str):
                print(f"  грешка: {d}")
            else:
                print(f"  {d:6.1f} cm")
            time.sleep(0.3)

except KeyboardInterrupt:
    print("\nСпряно от потребителя.")
finally:
    GPIO.cleanup()

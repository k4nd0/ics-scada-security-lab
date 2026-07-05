#!/usr/bin/env python3
"""
Атака 6 — Извличане на алармените прагове чрез поведенчески анализ (T0877)
Допълва Фаза 1: вместо да се сваля .st файлът, праговете се ИЗВЕЖДАТ от
данните, събрани в Атака 5 (process_profile.csv).

Принцип: нападателят корелира tank_level с red_led. Границата, при която
red_led се сменя 0->1, е алармения праг. Не е нужен достъп до изходния код.

Стартиране:  python3 attack6_infer_thresholds.py process_profile.csv
"""

import csv
import sys

CSV_FILE = sys.argv[1] if len(sys.argv) > 1 else "process_profile.csv"

rows = []
try:
    with open(CSV_FILE) as f:
        for r in csv.DictReader(f):
            rows.append(r)
except FileNotFoundError:
    print(f"[-] Няма файл {CSV_FILE}. Пусни първо attack5_collect.py.")
    raise SystemExit

if not rows:
    print("[-] CSV файлът е празен.")
    raise SystemExit

print(f"[+] Анализирам {len(rows)} точки от {CSV_FILE}\n")

# Събери двойки (ниво, аларма) и (температура, аларма)
low_alarm_lvls = []    # нива, при които аларма И ниско ниво
high_alarm_lvls = []   # нива, при които аларма И високо ниво
normal_lvls = []       # нива без аларма
temps_alarm = []
temps_normal = []

for r in rows:
    try:
        lvl = int(r["tank_level"])
        temp = int(r["temperature_x10"])
        red = int(r["red_led"])
    except (ValueError, KeyError):
        continue
    if red == 1:
        # аларма — но от ниво или температура?
        if lvl < 50:
            low_alarm_lvls.append(lvl)
        else:
            high_alarm_lvls.append(lvl)
        temps_alarm.append(temp)
    else:
        normal_lvls.append(lvl)
        temps_normal.append(temp)

print("=" * 55)
print("ИЗВЕДЕНИ АЛАРМЕНИ ПРАГОВЕ (без достъп до .st кода)")
print("=" * 55)

# Нисък праг: макс ниво с ниска аларма vs мин нормално ниво
if low_alarm_lvls and normal_lvls:
    max_low_alarm = max(low_alarm_lvls)
    min_normal = min([l for l in normal_lvls if l < 50] or [max_low_alarm+1])
    print(f"\n[НИСЪК ПРАГ]")
    print(f"  Най-високо ниво с аларма (ниско): {max_low_alarm}%")
    print(f"  Най-ниско нормално ниво:          {min_normal}%")
    print(f"  => Прагът е между {max_low_alarm} и {min_normal} "
          f"(≈ {max_low_alarm+1}%)")

# Висок праг
if high_alarm_lvls and normal_lvls:
    min_high_alarm = min(high_alarm_lvls)
    max_normal = max([l for l in normal_lvls if l < min_high_alarm] or [min_high_alarm-1])
    print(f"\n[ВИСОК ПРАГ]")
    print(f"  Най-ниско ниво с аларма (високо): {min_high_alarm}%")
    print(f"  Най-високо нормално ниво:         {max_normal}%")
    print(f"  => Прагът е между {max_normal} и {min_high_alarm} "
          f"(≈ {min_high_alarm-1}%)")

# Температурен праг
if temps_alarm and temps_normal:
    print(f"\n[ТЕМПЕРАТУРЕН ПРАГ]")
    print(f"  Диапазон нормални темп: "
          f"{min(temps_normal)/10:.1f}-{max(temps_normal)/10:.1f}C")

print("\n" + "=" * 55)
print("ИЗВОД: Нападателят знае праговете само от наблюдение.")
print("Стелт стойност за Фаза 2: 16% (точно над ниския праг 15%)")
print("=" * 55)

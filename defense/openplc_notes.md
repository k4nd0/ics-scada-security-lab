# OpenPLC Configuration

URL: http://192.168.10.10:8080 (openplc/openplc — CHANGE THE PASSWORD!)
Hardware layer: Blank (the bridge drives the GPIO)
Program: pump_station.st (thresholds 15/85/55 °C)
Modbus server: port 502, Unit ID 1

## Startup
1. Hardware → Blank → Save
2. Programs → pump_station.st → Compile → Launch
3. Dashboard → Start PLC

## GPIO map
- BCM 4  (Pin 7)  — DHT22 DATA
- BCM 23 (Pin 16) — HC-SR04 TRIG
- BCM 27 (Pin 13) — HC-SR04 ECHO (divider 1kΩ + 2.2kΩ)
- BCM 17 (Pin 11) — Relay IN
- BCM 22 (Pin 15) — Green LED (220Ω)
- BCM 10 (Pin 19) — Red LED (220Ω)

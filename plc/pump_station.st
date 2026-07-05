PROGRAM pump_station
(*
  Помпена станция — управляваща логика за лабораторния ICS стенд.
  Прагове (уеднаквени с Ladder, SCADA алармите и Grafana):
    - ниско ниво:  под 15 %
    - високо ниво: над 85 %
    - висока темп: над 55.0 C  (в регистъра се пази x10 -> сравнение > 550)

  Located променливи (мапинг към Modbus чрез OpenPLC):
    %QW0 tank_level   <- пише се от modbus_bridge.py (ниво 0..100 %)
    %QW1 temperature  <- пише се от modbus_bridge.py (temp x10)
    %QW2 humidity     <- пише се от modbus_bridge.py (hum x10; само за SCADA)
    %QX0.0 pump_relay -> реле GPIO17   |  %QX0.1 green_led -> GPIO22
    %QX0.2 red_led    -> GPIO10
*)

VAR
    tank_level   AT %QW0   : UINT;
    temperature  AT %QW1   : INT;
    humidity     AT %QW2   : UINT;

    pump_relay   AT %QX0.0 : BOOL;
    green_led    AT %QX0.1 : BOOL;
    red_led      AT %QX0.2 : BOOL;
END_VAR

(* Rung 1: клапата (релето) е отворена само при нормално ниво *)
IF (tank_level > 15) AND (tank_level < 85) THEN
    pump_relay := TRUE;
ELSE
    pump_relay := FALSE;
END_IF;

(* Rung 2: аларма при ниско/високо ниво ИЛИ висока температура (55.0 C = 550) *)
IF (tank_level < 15) OR (tank_level > 85) OR (temperature > 550) THEN
    red_led := TRUE;
ELSE
    red_led := FALSE;
END_IF;

(* Rung 3: зелен LED свети в нормален режим (когато няма аларма) *)
green_led := NOT red_led;

END_PROGRAM


CONFIGURATION Config0

  RESOURCE Res0 ON PLC
    TASK Main(INTERVAL := T#50ms, PRIORITY := 0);
    PROGRAM Inst0 WITH Main : pump_station;
  END_RESOURCE

END_CONFIGURATION

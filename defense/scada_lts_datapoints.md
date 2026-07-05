# Scada-LTS Data Points Configuration

Data Source: OpenPLC (192.168.10.10:502, Modbus IP, Slave ID 1)

| Point       | Register range    | Type             | Offset | Settable |
|-------------|-------------------|------------------|--------|----------|
| tank_level  | Holding register  | 2-byte unsigned  | 0      | yes      |
| temperature | Holding register  | 2-byte signed    | 1      | yes      |
| humidity    | Holding register  | 2-byte unsigned  | 2      | no       |
| pump_relay  | Coil status       | Binary           | 0      | yes      |
| green_led   | Coil status       | Binary           | 1      | no       |
| red_led     | Coil status       | Binary           | 2      | no       |

Temperature and humidity: multiplier x0.1 (297 → 29.7 °C)

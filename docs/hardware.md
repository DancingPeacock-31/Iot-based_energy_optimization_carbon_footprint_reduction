# Hardware notes

Planned low-voltage prototype (confirm exact module specifications before wiring):

- ESP32 development board
- INA219 or a power sensor rated for the selected load/current range
- BME280 temperature/humidity sensor
- BH1750 ambient-light sensor
- PIR occupancy sensor
- Optional microSD module and OLED
- Low-voltage LED, DC fan, or small motor
- Proper MOSFET/driver modules for switched loads
- Suitable regulated 5 V / 12 V DC supply

## Safety

- Do not connect homemade prototype circuitry directly to mains electricity.
- Check sensor logic levels, current limits, common-ground requirements, and load-driver ratings.
- A sensor's measurement range must match the selected load and supply.
- Keep a wiring diagram and record calibration/limitations.

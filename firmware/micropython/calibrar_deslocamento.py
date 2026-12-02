"""Pulso unico de 250 ms, autorizado para area livre de bancada no chao."""
import time
from machine import Pin, PWM

_pins = {p: Pin(p, Pin.OUT, value=0) for p in (16, 17, 18, 8)}
_pwms = []
try:
    for _p in (16, 18):
        _pwms.append(PWM(_pins[_p], freq=1000, duty_u16=0))
    time.sleep_ms(2000)
    for _pwm in _pwms:
        _pwm.duty_u16(95 * 257)
    time.sleep_ms(250)
finally:
    for _pwm in _pwms:
        _pwm.duty_u16(0)
        _pwm.deinit()
    for _pin in _pins.values():
        _pin.init(Pin.OUT, value=0)
print('PULSO_CONJUNTO_GPIO16_GPIO18_CONCLUIDO; MOTORES_PARADOS')

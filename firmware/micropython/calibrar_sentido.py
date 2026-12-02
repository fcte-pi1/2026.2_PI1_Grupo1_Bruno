"""Dois pulsos para identificar rodas e sentido; somente com rodas suspensas."""
import time
from machine import Pin, PWM

_pins = {p: Pin(p, Pin.OUT, value=0) for p in (16, 17, 18, 8)}
_pwm = None
try:
    time.sleep_ms(3000)
    for _numero in (16, 18):
        _pwm = PWM(_pins[_numero], freq=1000, duty_u16=0)
        try:
            _pwm.duty_u16(95 * 257)
            time.sleep_ms(700)
        finally:
            _pwm.duty_u16(0)
            _pwm.deinit()
            _pwm = None
            _pins[_numero].init(Pin.OUT, value=0)
        time.sleep_ms(2500)
finally:
    if _pwm is not None:
        _pwm.duty_u16(0)
        _pwm.deinit()
    for _pin in _pins.values():
        _pin.init(Pin.OUT, value=0)
print('PULSO_1=GPIO16; PULSO_2=GPIO18; MOTORES_PARADOS')

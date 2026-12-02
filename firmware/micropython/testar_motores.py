"""Teste unico em RAM. Exige rodas suspensas; nao persiste nem inicia no boot."""
import json
import time
from machine import Pin, PWM

_motores = [Pin(p, Pin.OUT, value=0) for p in (16, 17, 18, 8)]
_ea, _eb = Pin(11, Pin.IN, Pin.PULL_UP), Pin(12, Pin.IN, Pin.PULL_UP)
_da, _db = Pin(14, Pin.IN, Pin.PULL_UP), Pin(13, Pin.IN, Pin.PULL_UP)
_bordas = [0, 0]
_sentidos = [0, 0]

def _irq_e(pin):
    _bordas[0] += 1
    _sentidos[0] += 1 if _ea.value() == _eb.value() else -1

def _irq_d(pin):
    _bordas[1] += 1
    _sentidos[1] += 1 if _da.value() == _db.value() else -1

_pwm_atual = None
_resultados = []
try:
    _ea.irq(trigger=Pin.IRQ_RISING | Pin.IRQ_FALLING, handler=_irq_e)
    _da.irq(trigger=Pin.IRQ_RISING | Pin.IRQ_FALLING, handler=_irq_d)
    time.sleep_ms(2000)
    for _nome, _pino in zip(('E+', 'E-', 'D+', 'D-'), _motores):
        _bordas[0] = _bordas[1] = 0
        _sentidos[0] = _sentidos[1] = 0
        _pwm_atual = PWM(_pino, freq=1000, duty_u16=0)
        try:
            # Potencia equivalente ao teste de bancada encontrado na placa.
            _pwm_atual.duty_u16(95 * 257)
            time.sleep_ms(250)
        finally:
            _pwm_atual.duty_u16(0)
            _pwm_atual.deinit()
            _pwm_atual = None
            _pino.init(Pin.OUT, value=0)
        time.sleep_ms(200)
        _resultados.append({'comando': _nome, 'ms': 250, 'pwm_255': 95,
                            'bordas_E': _bordas[0], 'bordas_D': _bordas[1],
                            'contagem_E': _sentidos[0], 'contagem_D': _sentidos[1]})
        time.sleep_ms(1000)
finally:
    if _pwm_atual is not None:
        _pwm_atual.duty_u16(0)
        _pwm_atual.deinit()
    for _pino in _motores:
        _pino.init(Pin.OUT, value=0)
    _ea.irq(handler=None)
    _da.irq(handler=None)
print('TESTE_MOTORES', json.dumps(_resultados))
print('MOTORES_PARADOS')

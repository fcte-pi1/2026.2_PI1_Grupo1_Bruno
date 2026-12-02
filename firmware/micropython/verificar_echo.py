"""Inspeciona nivel logico e duracao do ECHO, sem movimentar o carrinho.

Nivel logico nao e medicao de tensao nem confirma alimentacao do sensor.
"""
import json
# Usuario confirmou a correcao fisica: TRIG37, ECHO via HV2/LV2 ao GPIO38.
import machine
import time
from machine import Pin

for _p in (16, 17, 18, 8):
    Pin(_p, Pin.OUT, value=0)

_resultados = []
for _nome, _t, _e in [('B_frontal', 37, 38), ('A_traseiro', 35, 36)]:
    _trig = Pin(_t, Pin.OUT, value=0)
    _echo = Pin(_e, Pin.IN)
    time.sleep_ms(100)
    _repouso = []
    for _i in range(50):
        _repouso.append(_echo.value())
        time.sleep_ms(2)
    _pulsos = []
    for _i in range(3):
        _antes = _echo.value()
        _trig.value(1)
        time.sleep_us(10)
        _trig.value(0)
        _duracao = machine.time_pulse_us(_echo, 1, 60000)
        time.sleep_ms(100)
        _pulsos.append({'antes': _antes, 'duracao_us': _duracao, 'apos_100ms': _echo.value()})
    _resultados.append({'canal': _nome, 'trig': _t, 'echo': _e,
                         'altos_em_repouso': sum(_repouso), 'amostras_repouso': len(_repouso),
                         'pulsos': _pulsos})
print('DIAGNOSTICO_ECHO', json.dumps(_resultados))
print('MOTORES_PARADOS')

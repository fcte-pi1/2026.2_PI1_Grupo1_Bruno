"""EXECUTAR SOMENTE apos confirmar SEGUNDA troca, agora dos fios LV1/LV2.

Manter a primeira troca HV1/HV2. Temporariamente:
frontal: TRIG37, ECHO -> HV1/LV1 -> GPIO38;
traseiro: TRIG35, ECHO -> HV2/LV2 -> GPIO36.
Os pares numericos voltam a 37/38 e 35/36, mas os canais do conversor mudaram.
"""
import json
import machine
import time
from machine import Pin

for _p in (16, 17, 18, 8):
    Pin(_p, Pin.OUT, value=0)
_resultado = []
try:
    for _nome, _t, _e in [('traseiro_HV2_LV2_GPIO36', 35, 36),
                          ('frontal_HV1_LV1_GPIO38', 37, 38)]:
        _trig = Pin(_t, Pin.OUT, value=0)
        _echo = Pin(_e, Pin.IN, pull=None)
        time.sleep_ms(100)
        _altos = 0
        for _i in range(50):
            _altos += _echo.value()
            time.sleep_ms(2)
        _amostras = []
        for _i in range(5):
            _antes = _echo.value()
            _trig.value(0)
            time.sleep_us(3)
            _trig.value(1)
            time.sleep_us(10)
            _trig.value(0)
            _us = machine.time_pulse_us(_echo, 1, 60000)
            _cm = _us * 0.0343 / 2 if _us > 0 and _antes == 0 else None
            time.sleep_ms(100)
            _amostras.append({'antes': _antes, 'pulso_us': _us,
                             'cm': round(_cm, 1) if _cm is not None and 2 <= _cm <= 400 else None,
                             'apos_100ms': _echo.value()})
        _resultado.append({'caminho': _nome, 'trig': _t, 'echo': _e,
                           'repouso_altos': _altos, 'repouso_total': 50, 'amostras': _amostras})
finally:
    for _p in (35, 36, 37, 38):
        Pin(_p, Pin.IN, pull=None)
    for _p in (16, 17, 18, 8):
        Pin(_p, Pin.OUT, value=0)
print('TESTE_CRUZADO_LV', json.dumps(_resultado))
print('MOTORES_PARADOS; PINOS_35_A_38_EM_ENTRADA')

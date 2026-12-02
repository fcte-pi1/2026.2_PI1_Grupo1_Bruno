"""Reteste solicitado dos quatro canais, sem movimento nem gravacao na placa.

Ultimos pares informados: A traseiro 35/36; B frontal 37/38;
C esquerdo 39/40; D direito 41/42. Registrar o estado fisico a cada execucao.
"""
import json
import machine
import time
from machine import Pin

for _p in (16, 17, 18, 8):
    Pin(_p, Pin.OUT, value=0)
_canais = [('A_traseiro', 35, 36), ('B_frontal', 37, 38),
           ('C_esquerdo', 39, 40), ('D_direito', 41, 42)]
_leituras = {nome: [] for nome, _, _ in _canais}
try:
    _hardware = [(nome, Pin(t, Pin.OUT, value=0), Pin(e, Pin.IN, pull=None))
                 for nome, t, e in _canais]
    for _rodada in range(7):
        for _nome, _trig, _echo in _hardware:
            _antes = _echo.value()
            _trig.value(0)
            time.sleep_us(3)
            _trig.value(1)
            time.sleep_us(10)
            _trig.value(0)
            _us = machine.time_pulse_us(_echo, 1, 30000)
            _cm = _us * 0.0343 / 2 if _us > 0 and _antes == 0 else None
            _leituras[_nome].append({'antes': _antes, 'pulso_us': _us,
                'cm': round(_cm, 1) if _cm is not None and 2 <= _cm <= 400 else None})
            time.sleep_ms(70)
finally:
    for _, _t, _e in _canais:
        Pin(_t, Pin.IN, pull=None)
        Pin(_e, Pin.IN, pull=None)
    for _p in (16, 17, 18, 8):
        Pin(_p, Pin.OUT, value=0)

_resumo = []
for _nome, _t, _e in _canais:
    _v = sorted(x['cm'] for x in _leituras[_nome] if x['cm'] is not None)
    _n = len(_v)
    _med = (_v[_n//2] if _n % 2 else (_v[_n//2-1] + _v[_n//2])/2) if _n else None
    _resumo.append({'canal': _nome, 'trig': _t, 'echo': _e, 'validas': _n,
                     'mediana_cm': round(_med, 1) if _med is not None else None,
                     'amostras': _leituras[_nome]})
print('RETESTE_TODOS', json.dumps(_resumo))
print('MOTORES_PARADOS; SENSORES_EM_ENTRADA')

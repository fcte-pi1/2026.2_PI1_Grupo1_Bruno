"""Identifica canais por GPIO, sem pressupor a orientacao fisica da planilha.

Posicionar o carro parado e comparar as medidas com as paredes/abertura.
Timeout nunca e convertido em distancia grande ou caminho livre.
"""
import json
import time
import machine
from machine import Pin

for _p in (16, 17, 18, 8):
    Pin(_p, Pin.OUT, value=0)

_canais = [
    ('A', 35, 36),
    ('B', 37, 38),
    ('C', 39, 40),
    ('D', 41, 42),
]
# Canal B suspenso: ECHO e TRIG relatados invertidos pelo usuario.
for _p in (37, 38):
    Pin(_p, Pin.IN, pull=None)
_hardware = [(nome, Pin(trig, Pin.OUT, value=0), Pin(echo, Pin.IN))
             for nome, trig, echo in _canais if nome != 'B']
_leituras = {nome: [] for nome, _, _ in _canais}
_pulsos = {nome: [] for nome, _, _ in _canais}

for _rodada in range(7):
    for _nome, _trig, _echo in _hardware:
        _trig.value(0)
        time.sleep_us(3)
        _trig.value(1)
        time.sleep_us(10)
        _trig.value(0)
        _us = machine.time_pulse_us(_echo, 1, 30000)
        _cm = _us * 0.0343 / 2 if _us > 0 else None
        _pulsos[_nome].append(_us)
        _leituras[_nome].append(round(_cm, 1) if _cm is not None and 2 <= _cm <= 400 else None)
        time.sleep_ms(70)

_resumo = []
for _nome, _trig_num, _echo_num in _canais:
    if _nome == 'B':
        _resumo.append({'canal': 'B', 'trig': 37, 'echo': 38,
                        'bloqueado': True, 'motivo': 'CORRIGIR_FIACAO_TRIG_E_ECHO',
                        'validas': 0, 'total': 0, 'mediana_cm': None})
        continue
    _validas = sorted(v for v in _leituras[_nome] if v is not None)
    _n = len(_validas)
    _mediana = (_validas[_n // 2] if _n % 2 else
                round((_validas[_n // 2 - 1] + _validas[_n // 2]) / 2, 1)) if _n else None
    _resumo.append({'canal': _nome, 'trig': _trig_num, 'echo': _echo_num,
                    'mediana_cm': _mediana, 'validas': _n, 'total': 7,
                    'min_cm': _validas[0] if _n else None,
                    'max_cm': _validas[-1] if _n else None,
                    'amostras_cm': _leituras[_nome], 'pulsos_us': _pulsos[_nome]})
print('MAPA_SENSORES', json.dumps(_resumo))
print('MOTORES_PARADOS')

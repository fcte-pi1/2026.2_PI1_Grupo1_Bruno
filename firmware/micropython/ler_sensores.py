"""Diagnostico temporario em RAM; nao grava arquivos nem movimenta motores."""
import gc
import json
import sys
import time
import machine
from machine import Pin

for _p in (16, 17, 18, 8):
    Pin(_p, Pin.OUT, value=0)

print('MODELO', sys.implementation)
print('RAM_LIVRE', gc.mem_free())
try:
    import esp
    print('FLASH_BYTES', esp.flash_size())
except (AttributeError, ImportError):
    pass

# GPIO37 pode estar ligado ao ECHO de 5 V segundo o rastreamento do usuario.
# Nao configurar como saida antes de corrigir a fiacao.
for _p in (37, 38):
    Pin(_p, Pin.IN, pull=None)
_sonares = [
    ('tras_A', Pin(35, Pin.OUT, value=0), Pin(36, Pin.IN)),
    ('direita', Pin(41, Pin.OUT, value=0), Pin(42, Pin.IN)),
    ('esquerda', Pin(39, Pin.OUT, value=0), Pin(40, Pin.IN)),
]
_resultado = {'frente_B': 'BLOQUEADO_ATE_CORRIGIR_FIACAO_TRIG_E_ECHO'}
for _nome, _trig, _echo in _sonares:
    _amostras = []
    for _i in range(4):
        _trig.value(0)
        time.sleep_us(3)
        _trig.value(1)
        time.sleep_us(10)
        _trig.value(0)
        _us = machine.time_pulse_us(_echo, 1, 25000)
        _cm = _us * 0.0343 / 2 if _us > 0 else None
        _amostras.append({'pulso_us': _us, 'cm': round(_cm, 1) if _cm is not None and 2 <= _cm <= 400 else None})
        time.sleep_ms(70)
    _resultado[_nome] = _amostras
print('SONARES', json.dumps(_resultado))
print('ENC_NIVEIS', json.dumps({str(_p): Pin(_p, Pin.IN, Pin.PULL_UP).value() for _p in (11, 12, 14, 13)}))
print('MOTORES_PARADOS')

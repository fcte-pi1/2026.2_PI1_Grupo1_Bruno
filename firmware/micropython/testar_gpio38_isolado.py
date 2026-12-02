"""Executar SO apos confirmar que o fio foi retirado do GPIO38 na ESP32.

Teste de resistores internos de entrada, sem configurar o pino como saida.
Nao equivale a medicao eletrica com multimetro ou osciloscopio.
"""
import json
import time
from machine import Pin

for _p in (16, 17, 18, 8):
    Pin(_p, Pin.OUT, value=0)
_resultados = []
try:
    for _nome, _pull in [('pull_down', Pin.PULL_DOWN), ('pull_up', Pin.PULL_UP)]:
        _entrada = Pin(38, Pin.IN, _pull)
        time.sleep_ms(30)
        _valores = []
        for _i in range(50):
            _valores.append(_entrada.value())
            time.sleep_ms(2)
        _resultados.append({'modo': _nome, 'altos': sum(_valores), 'total': 50})
finally:
    Pin(38, Pin.IN, pull=None)
print('GPIO38_ISOLADO', json.dumps(_resultados))
print('MOTORES_PARADOS; GPIO38_EM_ENTRADA_SEM_PULL')

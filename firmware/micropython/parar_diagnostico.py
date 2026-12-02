"""Deixa o canal frontal em entrada, sem pull, ate conferir a ligacao fisica."""
from machine import Pin

for _p in (16, 17, 18, 8):
    Pin(_p, Pin.OUT, value=0)
for _p in (37, 38):
    Pin(_p, Pin.IN, pull=None)
print('MOTORES_PARADOS; GPIO37_E_GPIO38_EM_ENTRADA; NAO_TESTAR_ATE_CORRIGIR_FIOS')

"""Inicializacao autonoma apos calibracao. Ctrl-C pelo USB interrompe o programa."""
from machine import Pin
for _p in (16, 17, 18, 8):
    Pin(_p, Pin.OUT, value=0)
try:
    from maze_robot import start
    start()
finally:
    for _p in (16, 17, 18, 8):
        Pin(_p, Pin.OUT, value=0)

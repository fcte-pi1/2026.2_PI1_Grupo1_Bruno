"""Executar somente com rodas suspensas confirmadas; dois pulsos de 200 ms."""
import time
from maze_robot import Robot

r = Robot()
try:
    time.sleep_ms(2000)
    for nome, roda in (('esquerda', r.left), ('direita', r.right)):
        antes = (r.left.count, r.right.count)
        try:
            roda.drive(1, 95)
            time.sleep_ms(200)
        finally:
            r.stop()
        time.sleep_ms(200)
        print('PULSO', nome, 'CONTAGENS_ESQ_DIR',
              (r.left.count - antes[0], r.right.count - antes[1]))
        time.sleep_ms(2000)
finally:
    r.close()
print('MOTORES_PARADOS')

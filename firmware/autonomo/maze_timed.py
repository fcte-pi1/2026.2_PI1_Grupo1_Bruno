"""Segue em frente; escolhe outra direcao somente diante de obstaculo frontal."""
import maze_config as cfg
from maze_policy import distance


class TimedPolicy:
    def __init__(self, memory=None):
        self.memory = memory
        self.turning = None
        self.turn_steps = 0
        self.clear_seen = 0
        self.progress_anchor = None
        self.still = 0
        self.recovery_used = False

    def decide(self, frame):
        front = distance(frame.get('front'))
        left = distance(frame.get('left'))
        right = distance(frame.get('right'))
        current = (front, left, right)
        if front is None:
            self.clear_seen = 0
            return (0, 0, 0, 'sem_leitura')

        # Distancias constantes durante avanco nao provam que o carro travou.
        # A avaliacao de progresso so e aplicada a uma curva por obstaculo.
        if self.turning and self.progress_anchor and all(v is not None for v in current + self.progress_anchor):
            unchanged = all(abs(a - b) <= tolerance for a, b, tolerance in
                            zip(current, self.progress_anchor, (2.5, 1.5, 1.5)))
            self.still = self.still + 1 if unchanged else 0
            if not unchanged:
                self.progress_anchor = current
        else:
            self.still = 0
            self.progress_anchor = current

        if self.turning:
            if front >= cfg.TIMED_CLEAR_CM and self.turn_steps >= 3:
                self.clear_seen += 1
                if self.clear_seen < 3:
                    return (0, 0, 0, 'confirmando_abertura')
                self.turning = None
                self.turn_steps = 0
                self.clear_seen = 0
                self.recovery_used = False
                self.still = 0
            else:
                self.clear_seen = 0

        if self.turning is None and front <= cfg.TIMED_STOP_CM:
            sides = [(value, name) for value, name in ((left, 'left'), (right, 'right'))
                     if value is not None]
            if not sides:
                return (0, 0, 0, 'sem_leitura_lateral')
            self.turning = max(sides)[1]
            if self.memory is not None:
                self.turning = self.memory.prefer(frame) or self.turning

        if self.turning:
            if self.still >= 6:
                other = 'left' if self.turning == 'right' else 'right'
                space = left if other == 'left' else right
                if self.recovery_used or space is None or space < 12:
                    return (0, 0, 0, 'sem_progresso_no_giro')
                self.turning = other
                self.recovery_used = True
                self.turn_steps = 0
                self.clear_seen = 0
                self.still = 0
                self.progress_anchor = current
            self.turn_steps += 1
            if self.turn_steps > cfg.TIMED_TURN_MAX_STEPS:
                return (0, 0, 0, 'giro_sem_caminho')
            sign = 1 if self.turning == 'right' else -1
            return (sign * cfg.TIMED_TURN_PWM, -sign * cfg.TIMED_TURN_PWM,
                    cfg.TURN_MS, self.turning)

        # Mesmo comando nas duas rodas; laterais nao escolhem rumo com frente livre.
        duration = cfg.CAUTIOUS_MS if front < cfg.TIMED_SLOW_CM else cfg.FORWARD_MS
        return (cfg.TIMED_PWM, cfg.TIMED_PWM, duration, 'forward')

"""Decisoes de seguir parede direita; nenhuma dependencia de hardware."""
import maze_config as cfg


def distance(value):
    if isinstance(value, (int, float)) and 0 <= value <= 400:
        return value
    return None


class Policy:
    def __init__(self):
        self.cooldown = 0
        self.open_seen = 0

    def decide(self, frame):
        front = distance(frame.get('front'))
        left = distance(frame.get('left'))
        right = distance(frame.get('right'))
        if front is None:
            self.open_seen = 0
            return ('stop', 'sem_leitura_frontal', 0)
        if left is None and right is None:
            self.open_seen = 0
            return ('stop', 'sem_leituras_laterais', 0)

        if front <= cfg.FRONT_STOP_CM:
            self.open_seen = 0
            self.cooldown = cfg.TURN_COOLDOWN_STEPS
            if right is not None and right >= cfg.TURN_CLEAR_CM:
                return ('right', 0, 0)
            if left is not None and left >= cfg.TURN_CLEAR_CM:
                return ('left', 0, 0)
            if left is not None and right is not None:
                return ('uturn', 0, 0)
            return ('stop', 'cruzamento_sem_leitura_suficiente', 0)

        if right is not None and right >= cfg.OPEN_CM and self.cooldown == 0:
            self.open_seen += 1
            if self.open_seen >= 2:
                self.open_seen = 0
                self.cooldown = cfg.TURN_COOLDOWN_STEPS
                return ('right', 0, 0)
        else:
            self.open_seen = 0

        correction = 0
        if left is not None and right is not None and left < 12 and right < 12:
            correction = int(4 * (right - left) / 2)
        elif right is not None and right < cfg.OPEN_CM:
            correction = int(4 * (right - cfg.WALL_TARGET_CM))
        elif left is not None and left < cfg.OPEN_CM:
            correction = int(4 * (cfg.WALL_TARGET_CM - left))
        if left is not None and left < 3:
            correction = max(correction, 8)
        if right is not None and right < 3:
            correction = min(correction, -8)
        correction = max(-cfg.MAX_CORRECTION_TICKS, min(cfg.MAX_CORRECTION_TICKS, correction))
        step = cfg.SLOW_STEP_TICKS if front < cfg.FRONT_SLOW_CM else cfg.STEP_TICKS
        if self.cooldown:
            self.cooldown -= 1
        return ('forward', step + correction, step - correction)

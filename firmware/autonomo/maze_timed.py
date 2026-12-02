"""Desvio reativo: gira em pequenos passos ate a frente ficar livre."""
import maze_config as cfg
from maze_policy import distance


class TimedPolicy:
    def __init__(self):
        self.turning = None
        self.turn_steps = 0
        self.clear_seen = 0
        self.preferred = None
        self.preferred_seen = 0
        self.cooldown = 0
        self.progress_anchor = None
        self.still = 0
        self.recovery_used = False
        self.forward_anchor = None
        self.forward_still = 0
        self.close_side = None
        self.close_seen = 0

    def decide(self, frame):
        front = distance(frame.get('front'))
        left = distance(frame.get('left'))
        right = distance(frame.get('right'))
        current = (front, left, right)
        if self.turning and self.progress_anchor and all(v is not None for v in current + self.progress_anchor):
            # Compara com o ultimo progresso confirmado, nao apenas o quadro anterior.
            # Pequenas mudancas acumuladas indicam giro lento, nao travamento.
            unchanged = all(abs(a - b) <= tolerance for a, b, tolerance in zip(current, self.progress_anchor, (2.5, 1.5, 1.5)))
            self.still = self.still + 1 if unchanged else 0
            if not unchanged:
                self.progress_anchor = current
        else:
            self.still = 0
            self.progress_anchor = current
        if front is None or (left is None and right is None):
            self.clear_seen = 0
            self.preferred = None
            self.preferred_seen = 0
            self.forward_anchor = None
            self.forward_still = 0
            self.close_side = None
            self.close_seen = 0
            return (0, 0, 0, 'sem_leitura')
        if self.turning:
            if front >= cfg.TIMED_CLEAR_CM and self.turn_steps >= 3:
                self.clear_seen += 1
                if self.clear_seen < 3:
                    return (0, 0, 0, 'confirmando_abertura')
                self.turning = None
                self.turn_steps = 0
                self.clear_seen = 0
                self.cooldown = 4
                self.preferred = None
                self.preferred_seen = 0
                self.recovery_used = False
                self.still = 0
            else:
                self.clear_seen = 0
        if front <= 22 and self.turning is None:
            # Seleciona o lado com mais espaco; mantem o giro ate liberar a frente.
            self.turning = 'right' if right is not None and (left is None or right >= left) else 'left'
        if self.turning is None:
            close = 'right' if left is not None and left <= 4 and right is not None and right >= 12 else None
            if right is not None and right <= 4 and left is not None and left >= 12:
                close = 'left'
            self.close_seen = self.close_seen + 1 if close and close == self.close_side else int(close is not None)
            self.close_side = close
            if self.close_seen >= 2:
                self.turning = close
            if self.forward_anchor and all(v is not None for v in current + self.forward_anchor):
                unchanged = all(abs(a - b) <= tolerance for a, b, tolerance in zip(current, self.forward_anchor, (2.5, 1.5, 1.5)))
                self.forward_still = self.forward_still + 1 if unchanged else 0
                if not unchanged:
                    self.forward_anchor = current
                if self.forward_still >= 6:
                    openings = [(v, name) for v, name in ((left, 'left'), (right, 'right')) if v is not None and v >= 12]
                    if not openings:
                        return (0, 0, 0, 'preso_sem_espaco')
                    self.turning = max(openings)[1]
            elif self.forward_anchor is not None:
                self.forward_anchor = current
                self.forward_still = 0
        if self.turning is None and front >= 35:
            self.preferred = None
            self.preferred_seen = 0
        if self.turning is None and not self.cooldown and front < 35:
            candidates = [(value, name) for value, name in ((left, 'left'), (right, 'right'))
                          if value is not None and value >= 28 and value >= front + 12]
            preferred = max(candidates)[1] if candidates else None
            if preferred is not None:
                self.preferred_seen = self.preferred_seen + 1 if preferred == self.preferred else 1
                self.preferred = preferred
                if self.preferred_seen < 2:
                    return (0, 0, 0, 'confirmando_direcao')
                self.turning = preferred
                self.turn_steps = 0
                self.clear_seen = 0
            else:
                self.preferred = None
                self.preferred_seen = 0
        p = cfg.TIMED_PWM
        if self.turning:
            self.forward_anchor = None
            self.forward_still = 0
            self.close_side = None
            self.close_seen = 0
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
            p = cfg.TIMED_TURN_PWM
            self.turn_steps += 1
            if self.turn_steps > cfg.TIMED_TURN_MAX_STEPS:
                return (0, 0, 0, 'giro_sem_caminho')
            sign = 1 if self.turning == 'right' else -1
            return (sign * p, -sign * p, cfg.TURN_MS, self.turning)
        # Pequena correcao de rumo para afastar a lateral mais proxima.
        correction = 0
        if left is not None and right is not None and min(left, right) < 8:
            correction = max(-12, min(12, int((right - left) * 2)))
        elif left is not None and left < 5:
            correction = 10
        elif right is not None and right < 5:
            correction = -10
        lp = p + min(0, correction)
        rp = p - max(0, correction)
        duration = cfg.CAUTIOUS_MS if front < cfg.TIMED_SLOW_CM else cfg.FORWARD_MS
        if self.cooldown:
            self.cooldown -= 1
        if self.forward_anchor is None:
            self.forward_anchor = current
        return (lp, rp, duration, 'forward')

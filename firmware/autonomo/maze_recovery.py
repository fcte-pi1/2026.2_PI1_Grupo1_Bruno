"""Manobras limitadas para escapar; sem leituras validas permanece parado."""
import maze_config as cfg
from maze_policy import distance
from maze_timed import TimedPolicy


class RecoveryController:
    def __init__(self, memory=None):
        self.memory = memory
        self.policy = TimedPolicy(memory)
        self.tries = 0
        self.pending = []
        self.direction = None
        self.blocked_anchor = None
        self.previous_front = None
        self.previous_action = None
        self.good_forward = 0
        self.close_seen = 0
        self.release_seen = 0
        self.cooldown_reads = 0

    def begin_recovery(self, frame, cause):
        sides = [(distance(frame.get(name)), name) for name in ('left', 'right')]
        sides = [(value, name) for value, name in sides if value is not None]
        if not sides:
            return (0, 0, 0, 'sem_leitura_lateral')
        if self.tries >= cfg.RECOVERY_MAX_TRIES:
            self.blocked_anchor = dict(frame)
            self.cooldown_reads = 0
            return (0, 0, 0, 'aguardando_liberacao')
        self.tries += 1
        self.good_forward = 0
        self.close_seen = 0
        preferred = max(sides)[1]
        other = 'left' if self.direction == 'right' else 'right'
        if self.direction is not None and distance(frame.get(other)) is not None:
            preferred = other
        self.direction = preferred
        sign = 1 if preferred == 'right' else -1
        p = cfg.RECOVERY_PWM
        # Recuo muito breve: nao ha sonar traseiro, portanto nao alongar nem repetir livremente.
        back_ms = min(150, cfg.RECOVERY_BACK_MS + 30 * (self.tries - 1))
        self.pending = [(-p, -p, back_ms, 'recuperacao_recuo')]
        turn_power = cfg.RECOVERY_TURN_PWM
        self.pending += [(sign * turn_power, -sign * turn_power, cfg.TURN_MS,
                          'recuperacao_giro_' + preferred)] * (self.tries + 1)
        self.policy = TimedPolicy(self.memory)
        return (0, 0, 0, 'recuperacao_pausa_' + cause)

    def decide(self, frame):
        frame = {name: distance(frame.get(name)) for name in ('front', 'left', 'right')}
        front = frame['front']
        if front is None:
            self.good_forward = 0
            self.close_seen = 0
            self.previous_action = None
            self.release_seen = 0
            return (0, 0, 0, 'sem_leitura')
        if frame['left'] is None and frame['right'] is None and (self.pending or front <= cfg.TIMED_STOP_CM):
            self.release_seen = 0
            return (0, 0, 0, 'sem_leitura_lateral')
        if self.blocked_anchor is not None:
            self.cooldown_reads += 1
            changed = any(frame[name] is not None and self.blocked_anchor[name] is not None
                          and abs(frame[name] - self.blocked_anchor[name]) >= 8
                          for name in frame)
            self.release_seen = self.release_seen + 1 if front >= cfg.TIMED_CLEAR_CM and changed else 0
            if self.release_seen >= 3:
                self.__init__(self.memory)
            elif cfg.RECOVERY_REPEAT and not self.release_seen and self.cooldown_reads >= cfg.RECOVERY_PAUSE_FRAMES:
                last_direction = self.direction
                self.__init__(self.memory)
                self.direction = last_direction
                return self.begin_recovery(frame, 'novo_ciclo')
            else:
                return (0, 0, 0, 'aguardando_liberacao')
        if self.pending:
            action = self.pending.pop(0)
            if not self.pending:
                self.policy.turning = self.direction
                self.policy.turn_steps = self.tries + 1
            self.previous_action = action[3]
            self.previous_front = front
            return action
        self.close_seen = self.close_seen + 1 if front <= 4 else 0
        if self.close_seen >= 2:
            return self.begin_recovery(frame, 'frente_muito_proxima')
        action = self.policy.decide(frame)
        if action[3] in ('preso_sem_espaco', 'sem_progresso_no_giro', 'giro_sem_caminho'):
            return self.begin_recovery(frame, action[3])
        if self.tries and action[3] in ('left', 'right'):
            sign = 1 if action[3] == 'right' else -1
            action = (sign * cfg.RECOVERY_TURN_PWM, -sign * cfg.RECOVERY_TURN_PWM,
                      action[2], 'recuperacao_continua_' + action[3])
        if action[3] == 'forward' and self.previous_action == 'forward' and self.previous_front is not None:
            self.good_forward = self.good_forward + 1 if self.previous_front - front >= 1 else 0
            if self.good_forward >= 3:
                self.tries = 0
                self.direction = None
        else:
            self.good_forward = 0
        self.previous_front = front
        self.previous_action = action[3]
        return action

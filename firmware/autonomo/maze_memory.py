"""Memoria aproximada por odometria; preferencia, nunca proibicao de retorno.

Coordenadas em cm, rumo positivo para a direita. Nao faz localizacao absoluta:
patinagem, levantamento do carro e erro dos encoders deslocam o mapa estimado.
"""
import math
from maze_policy import distance


class RouteMemory:
    def __init__(self, left_ticks_cm, right_ticks_cm, track_cm, turn_scale=1,
                 cell_cm=15, max_cells=512):
        if min(left_ticks_cm, right_ticks_cm, track_cm, turn_scale, cell_cm) <= 0 or max_cells < 4:
            raise ValueError('Calibracao de odometria invalida')
        self.left_ticks_cm = left_ticks_cm
        self.right_ticks_cm = right_ticks_cm
        self.track_cm = track_cm
        self.turn_scale = turn_scale
        self.cell_cm = cell_cm
        self.max_cells = max_cells
        self.x = self.y = self.heading = 0.0
        self.visits = {}
        self.order = []
        self.last_cell = None
        self.enabled = True
        self.missing_encoder = 0
        self.choices = 0
        self._visit()

    def cell(self, x, y):
        return (int(math.floor(x / self.cell_cm + 0.5)),
                int(math.floor(y / self.cell_cm + 0.5)))

    def _visit(self):
        key = self.cell(self.x, self.y)
        if key == self.last_cell:
            return
        if key not in self.visits:
            if len(self.order) >= self.max_cells:
                del self.visits[self.order.pop(0)]
            self.order.append(key)
        self.visits[key] = min(255, self.visits.get(key, 0) + 1)
        self.last_cell = key

    def update(self, left_ticks, right_ticks, commanded=False):
        if not self.enabled:
            return
        if commanded:
            self.missing_encoder = self.missing_encoder + 1 if not left_ticks or not right_ticks else 0
            if self.missing_encoder >= 3:
                # Sem odometria, continua com sensores e recuperacao, sem mapa.
                self.enabled = False
                return
        left = left_ticks / self.left_ticks_cm
        right = right_ticks / self.right_ticks_cm
        travel = (left + right) / 2
        rotation = (left - right) / self.track_cm * self.turn_scale
        # Integra o arco em passos pequenos para nao pular celulas visitadas.
        steps = max(1, int(abs(travel) / (self.cell_cm / 4)) + 1,
                    int(abs(rotation) / 0.1) + 1)
        if steps > 200:
            self.enabled = False  # salto de encoder incompativel com pulsos curtos
            return
        angle = rotation / steps
        span = travel / steps
        for _ in range(steps):
            mid = self.heading + angle / 2
            self.x += span * math.cos(mid)
            self.y += span * math.sin(mid)
            self.heading = (self.heading + angle + math.pi) % (2 * math.pi) - math.pi
            self._visit()

    def score(self, side, available):
        angle = self.heading + (math.pi / 2 if side == 'right' else -math.pi / 2)
        cells = set()
        # Avalia ate duas celulas, apenas ate a distancia observada pelo sonar.
        for fraction in (0.75, 1.25, 1.75):
            span = min(self.cell_cm * fraction, available - 5)
            key = self.cell(self.x + span * math.cos(angle), self.y + span * math.sin(angle))
            if key != self.last_cell:
                cells.add(key)
        return sum(self.visits.get(key, 0) for key in cells)

    def prefer(self, frame):
        if not self.enabled:
            return None
        left, right = distance(frame.get('left')), distance(frame.get('right'))
        # Nao trocar um lado livre por parede ou leitura ausente para seguir o mapa.
        if left is None or right is None or min(left, right) < 22:
            return None
        scores = (self.score('left', left), self.score('right', right))
        if scores[0] == scores[1]:
            return None
        self.choices += 1
        return 'left' if scores[0] < scores[1] else 'right'

    def snapshot(self):
        return dict(x=round(self.x, 1), y=round(self.y, 1),
                    heading=round(self.heading * 180 / math.pi, 1),
                    cells=len(self.visits), enabled=self.enabled, choices=self.choices)

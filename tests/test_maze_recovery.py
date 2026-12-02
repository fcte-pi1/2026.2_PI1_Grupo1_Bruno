import sys
from pathlib import Path
import unittest
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'firmware' / 'autonomo'))
from maze_recovery import RecoveryController


class RecoveryTests(unittest.TestCase):
    def test_near_wall_stops_before_brief_reverse(self):
        p = RecoveryController()
        f = dict(front=3, left=20, right=30)
        p.decide(f)
        self.assertTrue(p.decide(f)[3].startswith('recuperacao_pausa_'))
        lp, rp, ms, action = p.decide(f)
        self.assertLess(lp, 0)
        self.assertLess(rp, 0)
        self.assertLessEqual(ms, 150)
        self.assertEqual(action, 'recuperacao_recuo')

    def test_missing_sensors_pause_recovery_without_consuming_moves(self):
        p = RecoveryController()
        p.begin_recovery(dict(front=3, left=20, right=30), 'teste')
        for _ in range(10):
            self.assertEqual(p.decide(dict(front=None, left=20, right=30))[:3], (0, 0, 0))
        self.assertEqual(p.decide(dict(front=3, left=20, right=30))[3], 'recuperacao_recuo')

    def test_stationary_car_has_only_three_reverse_attempts(self):
        p = RecoveryController()
        actions = []
        for _ in range(120):
            actions.append(p.decide(dict(front=3, left=20, right=30))[3])
            if actions[-1] == 'aguardando_liberacao':
                break
        self.assertEqual(actions.count('recuperacao_recuo'), 3)
        self.assertIn('recuperacao_giro_left', actions)
        self.assertIn('recuperacao_giro_right', actions)
        self.assertEqual(actions[-1], 'aguardando_liberacao')

    def test_clear_front_is_preferred_over_farther_side(self):
        p = RecoveryController()
        for front in (60, 58, 56):
            self.assertEqual(p.decide(dict(front=front, left=150, right=30))[3], 'forward')

    def test_waiting_car_resumes_after_space_changes(self):
        p = RecoveryController()
        for _ in range(120):
            if p.decide(dict(front=3, left=20, right=30))[3] == 'aguardando_liberacao':
                break
        for _ in range(2):
            self.assertEqual(p.decide(dict(front=45, left=20, right=30))[3], 'aguardando_liberacao')
        self.assertEqual(p.decide(dict(front=45, left=20, right=30))[3], 'forward')

    def test_continuous_mode_retries_after_motor_off_pause(self):
        p = RecoveryController()
        f = dict(front=3, left=20, right=30)
        for _ in range(120):
            if p.decide(f)[3] == 'aguardando_liberacao':
                break
        last_direction = p.direction
        for _ in range(5):
            self.assertEqual(p.decide(f)[:3], (0, 0, 0))
        self.assertEqual(p.decide(f)[3], 'recuperacao_pausa_novo_ciclo')
        self.assertNotEqual(p.direction, last_direction)
        self.assertEqual(p.decide(f)[3], 'recuperacao_recuo')

    def test_no_reading_keeps_repeated_attempts_stationary(self):
        p = RecoveryController()
        p.blocked_anchor = dict(front=3, left=20, right=30)
        for _ in range(50):
            self.assertEqual(p.decide(dict(front=None, left=20, right=30))[:3], (0, 0, 0))

    def test_recovery_turn_does_not_drop_power_after_initial_pulses(self):
        p = RecoveryController()
        f = dict(front=15, left=20, right=30)
        p.begin_recovery(f, 'teste')
        while p.pending:
            p.decide(f)
        lp, rp, ms, action = p.decide(f)
        self.assertEqual(abs(lp), 165)
        self.assertEqual(abs(rp), 165)
        self.assertEqual(action, 'recuperacao_continua_right')

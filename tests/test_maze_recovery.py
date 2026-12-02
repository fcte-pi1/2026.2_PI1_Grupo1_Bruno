import sys
from pathlib import Path
import unittest
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'firmware' / 'autonomo'))
from maze_recovery import RecoveryController
import maze_config as cfg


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
        for _ in range(cfg.RECOVERY_PAUSE_FRAMES - 1):
            self.assertEqual(p.decide(f)[:3], (0, 0, 0))
        self.assertEqual(p.decide(f)[3], 'recuperacao_pausa_novo_ciclo')
        self.assertNotEqual(p.direction, last_direction)
        self.assertEqual(p.decide(f)[3], 'recuperacao_recuo')

    def test_no_reading_keeps_repeated_attempts_stationary(self):
        p = RecoveryController()
        p.blocked_anchor = dict(front=3, left=20, right=30)
        for _ in range(50):
            self.assertEqual(p.decide(dict(front=None, left=20, right=30))[:3], (0, 0, 0))

    def test_thousands_of_failed_attempts_do_not_disable_recovery(self):
        p = RecoveryController()
        actions = [p.decide(dict(front=3, left=20, right=30))[3] for _ in range(10000)]
        self.assertGreater(actions.count('recuperacao_recuo'), 1000)
        for start in range(0, 10000, 100):
            self.assertIn('recuperacao_recuo', actions[start:start + 100])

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

    def test_open_surface_does_not_trigger_recovery(self):
        p = RecoveryController()
        for _ in range(100):
            self.assertEqual(p.decide(dict(front=50, left=None, right=None))[3], 'forward')
        self.assertEqual(p.tries, 0)

    def test_pending_maneuver_waits_for_lateral_echoes(self):
        p = RecoveryController()
        p.begin_recovery(dict(front=3, left=20, right=30), 'teste')
        before = len(p.pending)
        self.assertEqual(p.decide(dict(front=30, left=None, right=None))[:3], (0, 0, 0))
        self.assertEqual(len(p.pending), before)

    def test_recovery_without_any_side_measurement_waits(self):
        p = RecoveryController()
        self.assertEqual(p.begin_recovery(dict(front=3, left=None, right=None), 'teste')[:3], (0, 0, 0))
        self.assertEqual(p.tries, 0)

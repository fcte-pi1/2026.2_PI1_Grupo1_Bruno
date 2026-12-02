import sys
from pathlib import Path
import unittest
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'firmware' / 'autonomo'))
from maze_timed import TimedPolicy


class TimedTests(unittest.TestCase):
    def test_invalid_front_never_moves(self):
        for value in (None, -1, float('nan')):
            self.assertEqual(TimedPolicy().decide(dict(front=value, left=30, right=30))[:3], (0, 0, 0))

    def test_turn_persists_until_front_clears(self):
        p = TimedPolicy()
        self.assertEqual(p.decide(dict(front=8, left=30, right=4))[3], 'left')
        self.assertEqual(p.decide(dict(front=16, left=4, right=30))[3], 'left')
        self.assertEqual(p.decide(dict(front=24, left=4, right=30))[3], 'left')
        for _ in range(2):
            self.assertEqual(p.decide(dict(front=35, left=4, right=30))[3], 'confirmando_abertura')
        self.assertEqual(p.decide(dict(front=35, left=4, right=30))[3], 'forward')

    def test_alternating_far_echo_does_not_restart_forward(self):
        p = TimedPolicy()
        p.decide(dict(front=5, left=4, right=30))
        for front in [40, 5] * 10:
            self.assertNotEqual(p.decide(dict(front=front, left=4, right=30))[3], 'forward')

    def test_starts_turn_before_reaching_wall(self):
        self.assertEqual(TimedPolicy().decide(dict(front=17, left=4, right=30))[3], 'right')

    def test_failed_turn_stops(self):
        p = TimedPolicy()
        for _ in range(6):
            self.assertGreater(p.decide(dict(front=4, left=4, right=4))[2], 0)
        self.assertEqual(p.decide(dict(front=4, left=4, right=4))[:3], (0, 0, 0))

    def test_close_right_slows_left_wheel(self):
        lp, rp, ms, action = TimedPolicy().decide(dict(front=30, left=10, right=2))
        self.assertLess(lp, rp)

    def test_unknown_side_not_assumed_open(self):
        self.assertEqual(TimedPolicy().decide(dict(front=5, left=20, right=None))[3], 'left')

    def test_prefers_confirmed_larger_side_before_wall(self):
        p = TimedPolicy()
        f = dict(front=30, left=60, right=20)
        self.assertEqual(p.decide(f)[3], 'confirmando_direcao')
        self.assertEqual(p.decide(f)[3], 'left')

    def test_single_large_side_reading_does_not_turn(self):
        p = TimedPolicy()
        p.decide(dict(front=30, left=60, right=20))
        self.assertEqual(p.decide(dict(front=30, left=10, right=20))[3], 'forward')

    def test_small_space_difference_keeps_heading(self):
        self.assertEqual(TimedPolicy().decide(dict(front=30, left=35, right=32))[3], 'forward')

    def test_missing_side_cannot_win_priority(self):
        self.assertEqual(TimedPolicy().decide(dict(front=30, left=None, right=20))[3], 'forward')

    def test_stuck_turn_tries_other_measured_open_side_then_stops(self):
        p = TimedPolicy()
        f = dict(front=15, left=30, right=35)
        self.assertEqual(p.decide(f)[3], 'right')
        for _ in range(5):
            self.assertEqual(p.decide(f)[3], 'right')
        self.assertEqual(p.decide(f)[3], 'left')
        for _ in range(5):
            self.assertEqual(p.decide(f)[3], 'left')
        self.assertEqual(p.decide(f)[3], 'sem_progresso_no_giro')

    def test_slow_accumulated_turn_is_not_stall(self):
        p = TimedPolicy()
        for i in range(12):
            self.assertEqual(p.decide(dict(front=15 + i * 0.6, left=4, right=30))[3], 'right')

    def test_turn_accepts_confirmed_25cm_opening(self):
        p = TimedPolicy()
        for front in (10, 15, 20):
            p.decide(dict(front=front, left=15, right=30))
        for _ in range(2):
            self.assertEqual(p.decide(dict(front=25, left=15, right=30))[3], 'confirmando_abertura')
        self.assertEqual(p.decide(dict(front=25, left=15, right=30))[3], 'forward')

    def test_turn_requests_recovery_after_16_pulses(self):
        p = TimedPolicy()
        for i in range(16):
            self.assertEqual(p.decide(dict(front=10 + (i % 2)*5, left=20+i*2, right=30+i*2))[3], 'right')
        self.assertEqual(p.decide(dict(front=10, left=52, right=62))[3], 'giro_sem_caminho')

    def test_forward_without_progress_tries_open_side(self):
        p = TimedPolicy()
        f = dict(front=35, left=20, right=25)
        for _ in range(6):
            self.assertEqual(p.decide(f)[3], 'forward')
        self.assertEqual(p.decide(f)[3], 'right')

    def test_forward_stuck_without_side_space_stops(self):
        p = TimedPolicy()
        f = dict(front=35, left=5, right=6)
        for _ in range(6):
            self.assertEqual(p.decide(f)[3], 'forward')
        self.assertEqual(p.decide(f)[3], 'preso_sem_espaco')

    def test_confirmed_close_left_turns_toward_free_right(self):
        p = TimedPolicy()
        f = dict(front=35, left=3, right=20)
        self.assertEqual(p.decide(f)[3], 'forward')
        self.assertEqual(p.decide(f)[3], 'right')

    def test_slow_forward_progress_is_not_stall(self):
        p = TimedPolicy()
        for i in range(15):
            self.assertEqual(p.decide(dict(front=39 - i * 0.6, left=20, right=20))[3], 'forward')

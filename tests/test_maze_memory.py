import math
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'firmware' / 'autonomo'))
from maze_memory import RouteMemory
from maze_timed import TimedPolicy
from maze_recovery import RecoveryController


class MemoryTests(unittest.TestCase):
    def memory(self, **kwargs):
        return RouteMemory(10, 10, 10, **kwargs)

    def turn(self, memory, degrees):
        ticks = degrees * math.pi / 180 * 10 / 2 * 10
        memory.update(ticks, -ticks)

    def right_branch_visited(self):
        m = self.memory()
        self.turn(m, 90)
        m.update(300, 300)
        m.update(-300, -300)
        self.turn(m, -90)
        return m

    def test_measured_straight_calibration(self):
        m = RouteMemory(211 / 6, 184 / 6, 9, 90 / 64.38347)
        m.update(211, 184)
        self.assertAlmostEqual(m.x, 6)
        self.assertAlmostEqual(m.y, 0)
        self.assertAlmostEqual(m.heading, 0)

    def test_measured_right_turn_calibration(self):
        m = RouteMemory(211 / 6, 184 / 6, 9, 90 / 64.38347)
        m.update(163, -168)
        self.assertAlmostEqual(m.heading * 180 / math.pi, 90, places=3)

    def test_reverse_returns_to_origin_and_remembers_path(self):
        m = self.memory()
        m.update(300, 300)
        m.update(-300, -300)
        self.assertAlmostEqual(m.x, 0)
        self.assertGreater(m.visits[(1, 0)], 1)
        self.assertGreater(m.visits[(0, 0)], 1)

    def test_stationary_frames_do_not_create_visits(self):
        m = self.memory()
        for _ in range(500):
            m.update(0, 0)
        self.assertEqual(m.visits, {(0, 0): 1})

    def test_returns_to_junction_and_selects_unvisited_left(self):
        m = self.right_branch_visited()
        self.assertEqual(TimedPolicy(m).decide(dict(front=10, left=30, right=60))[3], 'left')

    def test_global_orientation_is_used_after_turnaround(self):
        m = self.right_branch_visited()
        self.turn(m, 180)
        self.assertEqual(m.prefer(dict(left=60, right=30)), 'right')

    def test_memory_does_not_interrupt_clear_front(self):
        m = self.right_branch_visited()
        self.assertEqual(TimedPolicy(m).decide(dict(front=40, left=30, right=60))[3], 'forward')

    def test_memory_cannot_select_wall_or_unknown_side(self):
        for left in (None, 8):
            m = self.right_branch_visited()
            self.assertEqual(TimedPolicy(m).decide(dict(front=10, left=left, right=60))[3], 'right')

    def test_all_visited_still_allows_movement(self):
        m = self.right_branch_visited()
        self.turn(m, -90)
        m.update(300, 300)
        m.update(-300, -300)
        self.turn(m, 90)
        self.assertGreater(TimedPolicy(m).decide(dict(front=10, left=30, right=30))[2], 0)

    def test_recovery_retains_memory_across_repeated_cycles(self):
        m = self.right_branch_visited()
        r = RecoveryController(m)
        for _ in range(400):
            r.decide(dict(front=3, left=30, right=30))
            self.assertIs(r.memory, m)
            self.assertIs(r.policy.memory, m)

    def test_encoder_failure_disables_only_memory(self):
        m = self.right_branch_visited()
        for _ in range(3):
            m.update(10, 0, commanded=True)
        self.assertFalse(m.enabled)
        self.assertEqual(TimedPolicy(m).decide(dict(front=10, left=30, right=60))[3], 'right')

    def test_memory_bound_does_not_stop_navigation(self):
        m = self.memory(max_cells=4)
        for _ in range(200):
            m.update(150, 150)
        self.assertLessEqual(len(m.visits), 4)
        self.assertTrue(m.enabled)
        self.assertGreater(TimedPolicy(m).decide(dict(front=10, left=30, right=60))[2], 0)

    def test_bad_calibration_rejected(self):
        with self.assertRaises(ValueError):
            RouteMemory(0, 10, 10)


if __name__ == '__main__':
    unittest.main()

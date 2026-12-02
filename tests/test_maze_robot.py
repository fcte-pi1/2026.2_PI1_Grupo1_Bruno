"""Exercita o driver real com GPIO, PWM, encoders e relogio simulados."""
import importlib
import contextlib
import io
from pathlib import Path
import sys
import types
import tempfile
import unittest
from unittest.mock import patch, Mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'firmware' / 'autonomo'))


class Pin:
    OUT, IN, PULL_UP, PULL_DOWN, IRQ_RISING, IRQ_FALLING = 1, 0, 2, 3, 1, 2
    handlers = {}
    def __init__(self, number, mode=0, pull=None, value=0):
        self.number, self.level = number, value
    def init(self, mode, pull=None, value=0):
        self.level = value
    def value(self, value=None):
        if value is not None:
            self.level = value
        return self.level
    def irq(self, trigger=None, handler=None):
        self.handlers[self.number] = handler


class PWM:
    instances = []
    def __init__(self, pin, freq=1000, duty_u16=0):
        self.pin, self.duty, self.closed = pin.number, duty_u16, False
        self.instances.append(self)
    def duty_u16(self, value):
        self.duty = value
    def deinit(self):
        self.closed = True
        self.duty = 0


class Clock:
    def __init__(self):
        self.now = 0
        self.moving = True
        self.activation_seen = False
    def ticks_ms(self):
        return self.now
    def ticks_add(self, value, delta):
        return value + delta
    def ticks_diff(self, end, start):
        return end - start
    def sleep_us(self, value):
        pass
    def sleep_ms(self, value):
        self.now += value
        for pwm in PWM.instances:
            if pwm.duty and not pwm.closed:
                self.activation_seen = True
                encoder = 14 if pwm.pin in (8, 18) else 11
                callback = Pin.handlers.get(encoder)
                if self.moving and callback:
                    for _ in range(5):
                        callback(None)


class DriverTests(unittest.TestCase):
    def setUp(self):
        Pin.handlers = {}
        PWM.instances = []
        self.clock = Clock()
        self.pulse = lambda pin, level, timeout: 580
        fake_machine = types.SimpleNamespace(Pin=Pin, PWM=PWM,
            time_pulse_us=lambda *args: self.pulse(*args))
        self.modules = patch.dict(sys.modules, {
            'machine': fake_machine,
            'micropython': types.SimpleNamespace(alloc_emergency_exception_buf=lambda n: None),
        })
        self.modules.start()
        sys.modules.pop('maze_robot', None)
        self.module = importlib.import_module('maze_robot')
        self.module.time = self.clock
        self.marker_dir = tempfile.TemporaryDirectory()
        self.module.MANUAL_STOP_FILE = str(Path(self.marker_dir.name) / 'manual_stop')
        fake_machine.PWRON_RESET = 1
        fake_machine.WDT_RESET = 3
        fake_machine.reset_cause = lambda: 0
        self.config = patch.multiple(self.module.cfg, MOTOR_CALIBRATED=True, TURN_CALIBRATED=True)
        self.config.start()
        self.robot = self.module.Robot()

    def tearDown(self):
        self.robot.close()
        self.marker_dir.cleanup()
        self.config.stop()
        self.modules.stop()
        sys.modules.pop('maze_robot', None)

    def assertStopped(self):
        self.assertTrue(all(pwm.duty == 0 for pwm in PWM.instances))

    def test_each_wheel_stops_at_its_own_target(self):
        self.assertEqual(self.robot.drive_ticks(20, 50), [20, 50])
        self.assertStopped()

    def test_encoder_counter_wrap_is_handled(self):
        self.robot.left.count = self.module.MASK - 5
        self.robot.right.count = self.module.MASK - 3
        self.assertEqual(self.robot.drive_ticks(-20, 25), [20, 25])
        self.assertStopped()

    def test_signed_encoder_tracks_reverse_and_coasting(self):
        wheel = self.robot.left
        wheel.drive(-1, 100)
        wheel.edge(None)
        wheel.stop()
        wheel.edge(None)
        self.assertEqual(wheel.signed_count, self.module.MASK - 1)
        wheel.drive(1, 100)
        wheel.edge(None)
        self.assertEqual(wheel.signed_count, self.module.MASK)
        wheel.edge(None)
        self.assertEqual(wheel.signed_count, 0)

    def test_no_encoder_progress_stops_both_motors(self):
        self.clock.moving = False
        with self.assertRaisesRegex(self.module.RobotFault, 'sem_resposta'):
            self.robot.drive_ticks(20, 20)
        self.assertLess(self.clock.now, 500)
        self.assertStopped()

    def test_movement_deadline_stops_both_motors(self):
        with self.assertRaisesRegex(self.module.RobotFault, 'tempo_maximo'):
            self.robot.drive_ticks(1000, 1000, timeout_ms=10)
        self.assertStopped()

    def test_invalid_front_does_not_activate_motors(self):
        self.pulse = lambda pin, level, timeout: -2 if pin.number == 36 else 580
        with self.assertRaisesRegex(self.module.RobotFault, 'sem_leitura_frontal'):
            self.robot.run(seconds=30, countdown=False)
        self.assertFalse(self.clock.activation_seen)
        self.assertStopped()

    def test_navigation_requires_calibration(self):
        self.module.cfg.TURN_CALIBRATED = False
        with self.assertRaisesRegex(self.module.RobotFault, 'calibracao_pendente'):
            self.robot.run(countdown=False)
        self.assertFalse(self.clock.activation_seen)
        self.assertStopped()

    def test_short_echo_is_obstacle_not_free_space(self):
        self.pulse = lambda *args: 50
        self.assertLess(self.robot.read_sensor('front'), 2)

    def test_timed_motion_finishes_without_encoder(self):
        self.clock.moving = False
        self.robot.drive_ms(105, 105, 80)
        self.assertEqual(self.clock.now, 80 + self.module.cfg.SETTLE_MS)
        self.assertStopped()

    def test_timed_motion_rejects_long_pulse(self):
        with self.assertRaises(ValueError):
            self.robot.drive_ms(105, 105, 2000)
        self.assertStopped()

    def test_timed_motion_stops_on_interruption(self):
        with patch.object(self.clock, 'sleep_ms', side_effect=KeyboardInterrupt):
            with self.assertRaises(KeyboardInterrupt):
                self.robot.drive_ms(105, 105, 80)
        self.assertStopped()

    def test_timed_run_missing_front_stays_stopped(self):
        self.robot.read_frame = lambda **kwargs: dict(front=None, left=20, right=20)
        with contextlib.redirect_stdout(io.StringIO()):
            self.robot.run_timed(seconds=180, countdown=False)
        self.assertEqual(self.clock.now, 180000)
        self.assertFalse(self.clock.activation_seen)
        self.assertStopped()

    def test_front_median_rejects_isolated_far_echo(self):
        values = iter((5, 20, 20, 50, 5))
        self.robot.read_sensor = lambda name: next(values)
        self.assertEqual(self.robot.read_frame(front_samples=3)['front'], 5)

    def test_front_median_requires_two_valid_returns(self):
        values = iter((None, None, 20, 20, 50, None))
        self.robot.read_sensor = lambda name: next(values)
        self.assertIsNone(self.robot.read_frame(front_samples=3)['front'])

    def test_boot_passes_time_limit_and_enables_watchdog(self):
        boot_robot = Mock(watchdog=None)
        with patch.object(self.module, 'Robot', return_value=boot_robot), \
             patch.multiple(self.module.cfg, AUTO_START=True, BOOT_RUN_SECONDS=30, NAVIGATION_MODE='timed'), \
             patch.object(self.module.machine, 'reset_cause', return_value=0, create=True), \
             patch.object(self.module.machine, 'WDT_RESET', 1, create=True):
            self.module.start()
        boot_robot.run_timed.assert_called_once_with(seconds=30, watchdog=True, record=True)
        boot_robot.close.assert_called_once()

    def test_boot_continuous_mode_has_no_time_limit(self):
        boot_robot = Mock(watchdog=None)
        with patch.object(self.module, 'Robot', return_value=boot_robot), \
             patch.multiple(self.module.cfg, AUTO_START=True, BOOT_RUN_SECONDS=None, NAVIGATION_MODE='timed'), \
             patch.object(self.module.machine, 'reset_cause', return_value=0, create=True), \
             patch.object(self.module.machine, 'WDT_RESET', 1, create=True):
            self.module.start()
        boot_robot.run_timed.assert_called_once_with(seconds=None, watchdog=True, record=True)

    def test_watchdog_reset_restarts_autonomous_navigation(self):
        boot_robot = Mock(watchdog=None)
        with patch.object(self.module, 'Robot', return_value=boot_robot), \
             patch.object(self.module.cfg, 'AUTO_START', True), \
             patch.object(self.module.machine, 'reset_cause', return_value=1, create=True), \
             patch.object(self.module.machine, 'WDT_RESET', 1, create=True):
            self.module.start()
        boot_robot.run_timed.assert_called_once()
        boot_robot.run.assert_not_called()
        boot_robot.close.assert_called_once()

    def test_runtime_exception_requests_reboot_after_closing_motors(self):
        boot_robot = Mock(watchdog=None)
        boot_robot.run_timed.side_effect = RuntimeError('falha_transitoria')
        with patch.object(self.module, 'Robot', return_value=boot_robot), \
             patch.object(self.module.machine, 'reset', create=True) as reset:
            reset.side_effect = lambda: boot_robot.close.assert_called_once()
            self.module.start()
        reset.assert_called_once()

    def test_manual_usb_stop_survives_watchdog_reset_but_not_power_cycle(self):
        Path(self.module.MANUAL_STOP_FILE).write_text('USB')
        with patch.object(self.module.machine, 'reset_cause', return_value=3):
            self.assertTrue(self.module.manual_stop_active())
            boot_robot = Mock(watchdog=None)
            with patch.object(self.module, 'Robot', return_value=boot_robot):
                self.module.start()
            boot_robot.run_timed.assert_not_called()
        with patch.object(self.module.machine, 'reset_cause', return_value=1):
            self.assertFalse(self.module.manual_stop_active())
        self.assertFalse(Path(self.module.MANUAL_STOP_FILE).exists())

    def test_three_minute_run_with_watchdog_does_not_write_serial(self):
        self.robot.read_frame = lambda **kw: dict(front=40, left=20, right=20)
        wdt = Mock()
        with patch.object(self.module.machine, 'WDT', return_value=wdt, create=True) as factory, \
             patch('builtins.print') as output:
            self.robot.run_timed(seconds=180, countdown=True, watchdog=True)
        factory.assert_called_once_with(timeout=5000)
        self.assertGreater(wdt.feed.call_count, 1000)
        output.assert_not_called()
        self.assertTrue(self.clock.activation_seen)
        self.assertStopped()

    def test_read_crossing_three_minute_deadline_does_not_move(self):
        def slow_read(**kwargs):
            self.clock.now += 180000
            return dict(front=40, left=20, right=20)
        self.robot.read_frame = slow_read
        self.robot.run_timed(seconds=180, countdown=False)
        self.assertFalse(self.clock.activation_seen)
        self.assertStopped()

    def test_fault_records_reason_after_stopping(self):
        logger = Mock()
        fake_log = types.SimpleNamespace(RunLog=Mock(return_value=logger))
        self.robot.read_frame = Mock(side_effect=RuntimeError('falha_teste'))
        with patch.dict(sys.modules, {'maze_log': fake_log}), \
             patch.object(self.module.machine, 'reset_cause', return_value=0, create=True):
            with self.assertRaisesRegex(RuntimeError, 'falha_teste'):
                self.robot.run_timed(seconds=180, countdown=False, record=True)
        self.assertEqual(logger.sample.call_count, 0)
        self.assertEqual(logger.finish.call_args.args[1], 'falha_teste')
        self.assertStopped()

    def test_temporary_missing_sensor_resumes_with_valid_space(self):
        frames = iter([dict(front=None, left=20, right=20)] * 3)
        self.robot.read_frame = lambda **kwargs: next(frames, dict(front=40, left=20, right=20))
        with contextlib.redirect_stdout(io.StringIO()):
            self.robot.run_timed(seconds=1, countdown=False)
        self.assertTrue(self.clock.activation_seen)
        self.assertStopped()


if __name__ == '__main__':
    unittest.main()

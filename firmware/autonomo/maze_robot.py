"""Navegacao autonoma em etapas curtas, medindo com os motores parados."""
import time
import machine
import micropython
import os
from machine import Pin, PWM
import maze_config as cfg
from maze_policy import Policy

MASK = (1 << 29) - 1
MANUAL_STOP_FILE = '/maze_manual_stop'


def remember_manual_stop():
    # Ctrl-C e uma ordem explicita: nao retomar sozinho apos reset do WDT.
    with open(MANUAL_STOP_FILE, 'w') as marker:
        marker.write('USB')
    os.sync()


def manual_stop_active():
    if machine.reset_cause() == machine.PWRON_RESET:
        try:
            os.remove(MANUAL_STOP_FILE)
        except OSError:
            pass
        return False
    try:
        os.stat(MANUAL_STOP_FILE)
        return True
    except OSError:
        return False


class RobotFault(Exception):
    pass


class Wheel:
    def __init__(self, forward, reverse, encoder):
        self.pins = [Pin(forward, Pin.OUT, value=0), Pin(reverse, Pin.OUT, value=0)]
        self.pwm = []
        self.count = 0
        self.signed_count = 0
        self.encoder_direction = 0
        self.encoder = Pin(encoder, Pin.IN, Pin.PULL_UP)
        try:
            for pin in self.pins:
                self.pwm.append(PWM(pin, freq=cfg.PWM_HZ, duty_u16=0))
            self.encoder.irq(trigger=Pin.IRQ_RISING | Pin.IRQ_FALLING, handler=self.edge)
        except BaseException:
            self.close()
            raise

    def edge(self, pin):
        self.count = (self.count + 1) & MASK
        self.signed_count = (self.signed_count + self.encoder_direction) & MASK

    def stop(self):
        for pwm in self.pwm:
            pwm.duty_u16(0)

    def drive(self, direction, power):
        self.stop()
        if direction:
            self.encoder_direction = 1 if direction > 0 else -1
            self.pwm[0 if direction > 0 else 1].duty_u16(power * 257)

    def close(self):
        self.encoder.irq(handler=None)
        for pwm in self.pwm:
            pwm.duty_u16(0)
            pwm.deinit()
        self.pwm = []
        for pin in self.pins:
            pin.init(Pin.OUT, value=0)


class Robot:
    def __init__(self):
        self.left = None
        self.right = None
        self.watchdog = None
        self.sensors = {}
        self.last_ping = time.ticks_add(time.ticks_ms(), -cfg.PING_INTERVAL_MS)
        micropython.alloc_emergency_exception_buf(100)
        for p in cfg.UNUSED_PINS:
            Pin(p, Pin.IN, pull=None)
        try:
            self.left = Wheel(cfg.LEFT_FORWARD, cfg.LEFT_REVERSE, cfg.LEFT_ENCODER_A)
            self.right = Wheel(cfg.RIGHT_FORWARD, cfg.RIGHT_REVERSE, cfg.RIGHT_ENCODER_A)
            for name, trig, echo in [('front', cfg.FRONT_TRIG, cfg.FRONT_ECHO),
                                      ('left', cfg.LEFT_TRIG, cfg.LEFT_ECHO),
                                      ('right', cfg.RIGHT_TRIG, cfg.RIGHT_ECHO)]:
                self.sensors[name] = (Pin(trig, Pin.OUT, value=0), Pin(echo, Pin.IN, pull=None))
        except BaseException:
            self.close()
            raise

    def feed(self):
        if self.watchdog is not None:
            self.watchdog.feed()

    def stop(self):
        if self.left is not None:
            self.left.stop()
        if self.right is not None:
            self.right.stop()

    def close(self):
        if self.left is not None:
            self.left.close()
            self.left = None
        if self.right is not None:
            self.right.close()
            self.right = None
        for trig, echo in self.sensors.values():
            trig.init(Pin.IN, pull=None)
            echo.init(Pin.IN, pull=None)

    def drive_ticks(self, left_target, right_target, power=None, timeout_ms=None):
        power = cfg.DRIVE_PWM if power is None else power
        timeout_ms = cfg.MOVE_TIMEOUT_MS if timeout_ms is None else timeout_ms
        if not (0 < power <= 110) or max(abs(left_target), abs(right_target)) > 1200:
            self.stop()
            raise ValueError('Comando de bancada fora dos limites')
        targets = [abs(left_target), abs(right_target)]
        wheels = [self.left, self.right]
        origins = [w.count for w in wheels]
        last_counts = [0, 0]
        start = time.ticks_ms()
        last_progress = [start, start]
        progress = [0, 0]
        try:
            self.left.drive(left_target, power)
            self.right.drive(right_target, power)
            while True:
                now = time.ticks_ms()
                done = True
                for i in range(2):
                    progress[i] = (wheels[i].count - origins[i]) & MASK
                    if progress[i] >= targets[i]:
                        wheels[i].stop()
                        continue
                    done = False
                    if progress[i] != last_counts[i]:
                        last_counts[i] = progress[i]
                        last_progress[i] = now
                    elif time.ticks_diff(now, last_progress[i]) > cfg.STALL_MS:
                        raise RobotFault('motor_ou_encoder_sem_resposta_' + str(i))
                if done:
                    break
                if time.ticks_diff(now, start) >= timeout_ms:
                    raise RobotFault('tempo_maximo_de_movimento')
                self.feed()
                time.sleep_ms(2)
        finally:
            self.stop()
        time.sleep_ms(cfg.SETTLE_MS)
        return [(w.count - origin) & MASK for w, origin in zip(wheels, origins)]

    def read_sensor(self, name):
        trig, echo = self.sensors[name]
        wait = cfg.PING_INTERVAL_MS - time.ticks_diff(time.ticks_ms(), self.last_ping)
        if wait > 0:
            time.sleep_ms(wait)
        self.feed()
        self.last_ping = time.ticks_ms()
        if echo.value():
            return None
        trig.value(0)
        time.sleep_us(3)
        trig.value(1)
        time.sleep_us(10)
        trig.value(0)
        pulse = machine.time_pulse_us(echo, 1, cfg.PING_TIMEOUT_US)
        if pulse <= 0:
            return None
        cm = pulse * 0.0343 / 2
        # Retorno muito curto e tratado como obstaculo proximo, nunca caminho livre.
        return round(cm, 1) if cm <= 400 else None

    def drive_ms(self, left_power, right_power, duration):
        if not (0 < duration <= 150) or max(abs(left_power), abs(right_power)) > 170:
            self.stop()
            raise ValueError('Pulso por tempo fora dos limites')
        try:
            self.left.drive(left_power, abs(left_power))
            self.right.drive(right_power, abs(right_power))
            start = time.ticks_ms()
            while time.ticks_diff(time.ticks_ms(), start) < duration:
                self.feed()
                time.sleep_ms(2)
        finally:
            self.stop()
        time.sleep_ms(cfg.SETTLE_MS)

    def run_timed(self, seconds=None, countdown=True, watchdog=False, record=False):
        from maze_recovery import RecoveryController
        if not cfg.MOTOR_CALIBRATED:
            raise RobotFault('sentido_pendente')
        memory = None
        if cfg.ROUTE_MEMORY_ENABLED:
            from maze_memory import RouteMemory
            memory = RouteMemory(cfg.LEFT_TICKS_PER_CM, cfg.RIGHT_TICKS_PER_CM,
                                 cfg.WHEEL_TRACK_CM, cfg.ODOMETRY_TURN_SCALE,
                                 cfg.MEMORY_CELL_CM)
        self.route_memory = memory
        policy = RecoveryController(memory)
        previous_counts = (self.left.signed_count, self.right.signed_count)
        commanded = False
        log = None
        started = None
        reason = 'tempo_concluido'
        try:
            if record:
                from maze_log import RunLog
                log = RunLog('last_run.jsonl', dict(seconds=seconds, pwm=cfg.TIMED_PWM,
                             turn_pwm=cfg.TIMED_TURN_PWM, forward_ms=cfg.FORWARD_MS,
                             turn_ms=cfg.TURN_MS, policy=cfg.NAVIGATION_POLICY,
                             route_memory=cfg.ROUTE_MEMORY_ENABLED,
                             reset_cause=machine.reset_cause()))
            if countdown:
                for i in range(cfg.START_DELAY_MS // 1000, 0, -1):
                    if cfg.CONSOLE_TELEMETRY:
                        print('INICIA_EM', i)
                    time.sleep_ms(1000)
            if watchdog:
                self.watchdog = machine.WDT(timeout=cfg.WATCHDOG_TIMEOUT_MS)
            start = time.ticks_ms()
            started = start
            while seconds is None or time.ticks_diff(time.ticks_ms(), start) < seconds * 1000:
                self.feed()
                frame = self.read_frame(front_samples=3)
                counts = (self.left.signed_count, self.right.signed_count)
                deltas = [(now - before + (MASK + 1) // 2) % (MASK + 1) - (MASK + 1) // 2
                          for now, before in zip(counts, previous_counts)]
                if memory is not None:
                    memory.update(deltas[0], deltas[1], commanded)
                previous_counts = counts
                commanded = False
                elapsed = time.ticks_diff(time.ticks_ms(), start)
                if seconds is not None and elapsed >= seconds * 1000:
                    break
                lp, rp, duration, action = policy.decide(frame)
                if log is not None:
                    self.feed()
                    log.sample(elapsed, frame, action, lp, rp, duration)
                    if memory is not None and log.count % 10 == 0 and log.count < log.max_records:
                        log._write(dict(event='odometria', ms=elapsed, pose=memory.snapshot()))
                    self.feed()
                if cfg.CONSOLE_TELEMETRY:
                    print('NAV', frame, action)
                if not duration:
                    self.stop()
                    # Permanece medindo durante o ensaio, sem insistir com motores travados.
                    time.sleep_ms(50 if action.startswith('confirmando_') else 300)
                    continue
                self.drive_ms(lp, rp, duration)
                commanded = bool(lp and rp)
        except KeyboardInterrupt:
            reason = 'interrompido_pelo_usb'
            self.stop()
            if watchdog:
                remember_manual_stop()
            raise
        except Exception as error:
            reason = str(error)
            raise
        finally:
            self.stop()
            if log is not None:
                self.feed()
                elapsed = time.ticks_diff(time.ticks_ms(), started) if started is not None else 0
                log.finish(elapsed, reason)
                self.feed()

    def read_frame(self, front_samples=1):
        self.stop()
        result = {}
        for name in ('front', 'right', 'left'):
            value = self.read_sensor(name)
            if value is None:
                value = self.read_sensor(name)
            result[name] = value
        if front_samples > 1:
            samples = [result['front']]
            for _ in range(front_samples - 1):
                samples.append(self.read_sensor('front'))
            valid = sorted(v for v in samples if v is not None)
            # Uma leitura distante isolada nao libera o avanco.
            result['front'] = valid[(len(valid) - 1) // 2] if len(valid) >= 2 else None
        return result

    def turn(self, direction):
        ticks = cfg.TURN_90_TICKS
        if direction == 'right':
            return self.drive_ticks(ticks, -ticks, cfg.TURN_PWM)
        if direction == 'left':
            return self.drive_ticks(-ticks, ticks, cfg.TURN_PWM)
        raise ValueError('Sentido de curva invalido')

    def run(self, seconds=None, countdown=True, watchdog=False):
        if not cfg.MOTOR_CALIBRATED or not cfg.TURN_CALIBRATED:
            raise RobotFault('calibracao_pendente')
        policy = Policy()
        try:
            if countdown:
                for i in range(cfg.START_DELAY_MS // 1000, 0, -1):
                    print('INICIA_EM', i)
                    time.sleep_ms(1000)
            if watchdog:
                self.watchdog = machine.WDT(timeout=2000)
            start = time.ticks_ms()
            failures = 0
            while seconds is None or time.ticks_diff(time.ticks_ms(), start) < seconds * 1000:
                self.feed()
                frame = self.read_frame()
                action = policy.decide(frame)
                if action[0] == 'stop':
                    self.stop()
                    failures += 1
                    if failures >= 5:
                        raise RobotFault(action[1])
                    time.sleep_ms(100)
                    continue
                failures = 0
                if action[0] == 'forward':
                    self.drive_ticks(action[1], action[2])
                elif action[0] in ('right', 'left'):
                    self.turn(action[0])
                elif action[0] == 'uturn':
                    self.turn('left')
                    self.turn('left')
                else:
                    raise RobotFault('acao_desconhecida')
        finally:
            self.stop()


def start():
    robot = Robot()
    restart = False
    try:
        if not cfg.AUTO_START:
            print('AUTONOMIA_DESABILITADA_PARA_CALIBRACAO')
            return
        if manual_stop_active():
            return
        if getattr(cfg, 'NAVIGATION_MODE', 'encoder') == 'timed':
            robot.run_timed(seconds=getattr(cfg, 'BOOT_RUN_SECONDS', None), watchdog=True,
                            record=getattr(cfg, 'RECORD_RUN', False))
        else:
            robot.run(seconds=getattr(cfg, 'BOOT_RUN_SECONDS', None), watchdog=True)
    except KeyboardInterrupt:
        robot.stop()
        remember_manual_stop()
    except Exception:
        # Reinicia sensores e politica em vez de permanecer parado alimentando WDT.
        restart = True
    finally:
        robot.close()
    if restart:
        time.sleep_ms(500)
        machine.reset()
        return
    # WDT nao pode ser desligado. Mantem estado parado ate reset ou Ctrl-C.
    while robot.watchdog is not None:
        robot.feed()
        time.sleep_ms(100)

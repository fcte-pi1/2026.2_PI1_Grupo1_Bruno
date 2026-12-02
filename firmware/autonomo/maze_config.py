"""Frente de navegacao = sensor A, anteriormente chamado traseiro pelo usuario."""
AUTO_START = True
# Funcionamento continuo; usuario observa3min e interrompe pela chave.
BOOT_RUN_SECONDS = None
RECORD_RUN = True
CONSOLE_TELEMETRY = False
WATCHDOG_TIMEOUT_MS = 5000
# Calibracao inicial medida em 02/12: 6 cm, 211/184 pulsos, eixo de 9 cm.
# Giro direito observado ~90 graus para 64.38347 graus estimados.
ROUTE_MEMORY_ENABLED = True
LEFT_TICKS_PER_CM = 211 / 6
RIGHT_TICKS_PER_CM = 184 / 6
WHEEL_TRACK_CM = 9
ODOMETRY_TURN_SCALE = 90 / 64.38347
MEMORY_CELL_CM = 15
RECOVERY_MAX_TRIES = 3
RECOVERY_REPEAT = True
RECOVERY_PAUSE_FRAMES = 2
RECOVERY_BACK_MS = 120
RECOVERY_PWM = 150
RECOVERY_TURN_PWM = 165
NAVIGATION_MODE = 'timed'
NAVIGATION_POLICY = 'straight_until_blocked'
TIMED_PWM = 150
TIMED_TURN_PWM = 140
FORWARD_MS = 120
CAUTIOUS_MS = 80
TURN_MS = 120
TIMED_CLEAR_CM = 25
TIMED_STOP_CM = 22
TIMED_SLOW_CM = 32
TIMED_TURN_MAX_STEPS = 16
MOTOR_CALIBRATED = True
TURN_CALIBRATED = False
START_DELAY_MS = 5000

# Primeiro pulso GPIO16: roda DIREITA nesta orientacao.
# Verificacao por distancia: 8/17 aumentavam distancia frontal.
# Pulso 18/16 reduziu frente de24,6 para19,9cm: sentido real para sensor A.
LEFT_FORWARD = 18
LEFT_REVERSE = 8
RIGHT_FORWARD = 16
RIGHT_REVERSE = 17
LEFT_ENCODER_A = 14
RIGHT_ENCODER_A = 11

FRONT_TRIG, FRONT_ECHO = 35, 36
LEFT_TRIG, LEFT_ECHO = 41, 42
RIGHT_TRIG, RIGHT_ECHO = 39, 40
# Canal B com defeito de leitura nao participa da navegacao.
UNUSED_PINS = (37, 38)

PWM_HZ = 1000
DRIVE_PWM = 95
TURN_PWM = 95
STEP_TICKS = 65
SLOW_STEP_TICKS = 40
TURN_90_TICKS = 200  # Valor de partida; calibrar no chao antes de AUTO_START.
SETTLE_MS = 100
STALL_MS = 350
MOVE_TIMEOUT_MS = 1800
PING_INTERVAL_MS = 65
PING_TIMEOUT_US = 25000
FRONT_STOP_CM = 9.0
FRONT_SLOW_CM = 16.0
OPEN_CM = 20.0
TURN_CLEAR_CM = 12.0
WALL_TARGET_CM = 4.5
MAX_CORRECTION_TICKS = 15
TURN_COOLDOWN_STEPS = 4

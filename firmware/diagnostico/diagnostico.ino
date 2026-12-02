#include <Arduino.h>
#include "pinos.h"

// Diagnostico de bancada. Nao inicia navegacao e nao movimenta ao ligar.
// Arduino-ESP32 3.3.13. USB CDC, ESP32-S3, PSRAM desativada neste diagnostico.
constexpr uint32_t PWM_HZ = 15000;
constexpr uint8_t PWM_BITS = 8;
constexpr uint8_t PWM_TESTE = 70;  // 27%: pode nao vencer o atrito de alguns motores.
constexpr uint32_t PULSO_MS = 250;
constexpr uint32_t ARMAR_MS = 10000;
constexpr uint32_t ECHO_TIMEOUT_US = 25000;
constexpr uint32_t INTERVALO_SONAR_MS = 70;
constexpr uint8_t PINOS_MOTOR[] = {MOTOR_E1, MOTOR_E2, MOTOR_D1, MOTOR_D2};

portMUX_TYPE encoderMux = portMUX_INITIALIZER_UNLOCKED;
volatile int32_t contagemE = 0;
volatile int32_t contagemD = 0;
bool pwmPronto = false;
bool armado = false;
bool movendo = false;
bool medirSensores = false;
uint32_t armadoEm = 0;
uint32_t motorLigadoEm = 0;
uint32_t ultimaMedida = 0;
uint32_t ultimoRelatorio = 0;
uint8_t proximoSensor = 0;
char entrada[48];
size_t entradaLen = 0;
bool descartarLinha = false;

void ARDUINO_ISR_ATTR encoderE() {
  const bool a = digitalRead(ENCODER_E_A);
  const bool b = digitalRead(ENCODER_E_B);
  portENTER_CRITICAL_ISR(&encoderMux);
  contagemE += (a == b) ? 1 : -1;
  portEXIT_CRITICAL_ISR(&encoderMux);
}

void ARDUINO_ISR_ATTR encoderD() {
  const bool a = digitalRead(ENCODER_D_A);
  const bool b = digitalRead(ENCODER_D_B);
  portENTER_CRITICAL_ISR(&encoderMux);
  contagemD += (a == b) ? 1 : -1;
  portEXIT_CRITICAL_ISR(&encoderMux);
}

void parar() {
  if (pwmPronto) {
    for (uint8_t p : PINOS_MOTOR) ledcWrite(p, 0);
  }
  movendo = false;
  armado = false;
}

void mostrarInfo() {
  Serial.printf("CHIP=%s REV=%u FLASH=%lu PSRAM_DETECTADA=%lu\n",
                ESP.getChipModel(), static_cast<unsigned>(ESP.getChipRevision()),
                static_cast<unsigned long>(ESP.getFlashChipSize()),
                static_cast<unsigned long>(ESP.getPsramSize()));
  Serial.println("PSRAM desativada na compilacao: zero nao identifica a variante do modulo.");
  Serial.printf("PWM=%s GPIO35_37=%s\n", pwmPronto ? "OK" : "FALHA",
                GPIO_35_37_CONFIRMADOS_LIVRES ? "liberados" : "bloqueados");
  Serial.println("Comandos (terminar com Enter): INFO, SENSORES, SILENCIO, ENC, ZERO, ARMAR, E+, E-, D+, D-, PARAR.");
  Serial.println("ARMAR permite UM pulso de 250 ms, em ate 10 s. Use somente com rodas suspensas.");
}

void mostrarEncoders() {
  int32_t e, d;
  portENTER_CRITICAL(&encoderMux);
  e = contagemE;
  d = contagemD;
  portEXIT_CRITICAL(&encoderMux);
  Serial.printf("ENC esquerda=%ld direita=%ld (bordas do canal A; sinal a calibrar)\n",
                static_cast<long>(e), static_cast<long>(d));
}

void pulso(uint8_t pino) {
  if (!pwmPronto || !armado || millis() - armadoEm >= ARMAR_MS) {
    parar();
    Serial.println("RECUSADO: envie ARMAR antes de cada pulso.");
    return;
  }
  parar();  // Zera todas as entradas antes de selecionar um sentido.
  medirSensores = false;
  Serial.println("PULSO 250 ms; parada automatica.");
  delayMicroseconds(100);
  if (!ledcWrite(pino, PWM_TESTE)) {
    parar();
    Serial.println("ERRO PWM: parado.");
    return;
  }
  motorLigadoEm = millis();
  movendo = true;
}

void executar(const char *cmd) {
  if (strcmp(cmd, "PARAR") == 0) {
    parar();
    medirSensores = false;
    Serial.println("PARADO");
    return;
  }
  // Enquanto gira, ignora qualquer comando que nao seja PARAR.
  // Nao escreve telemetria nem realiza leituras bloqueantes nesse periodo.
  if (movendo) return;
  if (strcmp(cmd, "INFO") == 0) mostrarInfo();
  else if (strcmp(cmd, "SENSORES") == 0) {
    medirSensores = true;
    Serial.println("Medidas sequenciais em cm; SEM_ECO nao significa caminho livre.");
  } else if (strcmp(cmd, "SILENCIO") == 0) medirSensores = false;
  else if (strcmp(cmd, "ENC") == 0) mostrarEncoders();
  else if (strcmp(cmd, "ZERO") == 0) {
    portENTER_CRITICAL(&encoderMux);
    contagemE = 0;
    contagemD = 0;
    portEXIT_CRITICAL(&encoderMux);
    Serial.println("ENC zerados");
  } else if (strcmp(cmd, "ARMAR") == 0) {
    if (!pwmPronto) {
      Serial.println("RECUSADO: falha ao inicializar PWM.");
      return;
    }
    armado = true;
    armadoEm = millis();
    Serial.println("ARMADO para um pulso. E+/E- ou D+/D- em ate 10 s.");
  } else if (strcmp(cmd, "E+") == 0) pulso(MOTOR_E1);
  else if (strcmp(cmd, "E-") == 0) pulso(MOTOR_E2);
  else if (strcmp(cmd, "D+") == 0) pulso(MOTOR_D1);
  else if (strcmp(cmd, "D-") == 0) pulso(MOTOR_D2);
  else if (cmd[0]) Serial.println("Comando desconhecido. Envie INFO.");
}

void lerComandos() {
  // Limite por ciclo evita que um fluxo serial continuo atrase a parada.
  for (uint8_t n = 0; n < 32 && Serial.available(); ++n) {
    const char c = Serial.read();
    if (c == '\r' || c == '\n') {
      if (!descartarLinha && entradaLen) {
        entrada[entradaLen] = '\0';
        executar(entrada);
      }
      entradaLen = 0;
      descartarLinha = false;
    } else if (!descartarLinha) {
      if (entradaLen < sizeof(entrada) - 1) entrada[entradaLen++] = c;
      else {
        descartarLinha = true;
        entradaLen = 0;
        parar();
      }
    }
  }
}

void medirProximoSensor() {
  if (millis() - ultimaMedida < INTERVALO_SONAR_MS) return;
  ultimaMedida = millis();
  const SensorConfig &s = SENSORES[proximoSensor];
  proximoSensor = (proximoSensor + 1) % 4;
  if (!s.habilitado) {
    Serial.printf("SONAR %s=BLOQUEADO_CONFIGURACAO\n", s.nome);
    return;
  }
  digitalWrite(s.trig, LOW);
  delayMicroseconds(3);
  digitalWrite(s.trig, HIGH);
  delayMicroseconds(10);
  digitalWrite(s.trig, LOW);
  const uint32_t duracao = pulseIn(s.echo, HIGH, ECHO_TIMEOUT_US);
  const float cm = duracao * 0.0343f / 2.0f;
  if (!duracao || cm < 2.0f || cm > 400.0f)
    Serial.printf("SONAR %s=SEM_ECO_OU_FORA_DA_FAIXA\n", s.nome);
  else Serial.printf("SONAR %s=%.1f cm\n", s.nome, cm);
}

void setup() {
  // Inicia as quatro entradas em nivel baixo antes de iniciar o USB.
  for (uint8_t p : PINOS_MOTOR) {
    pinMode(p, OUTPUT);
    digitalWrite(p, LOW);
  }
  uint8_t anexados = 0;
  for (uint8_t p : PINOS_MOTOR) {
    if (!ledcAttach(p, PWM_HZ, PWM_BITS)) break;
    ledcWrite(p, 0);
    ++anexados;
  }
  pwmPronto = anexados == 4;
  if (!pwmPronto) {
    for (uint8_t i = 0; i < anexados; ++i) ledcDetach(PINOS_MOTOR[i]);
    for (uint8_t p : PINOS_MOTOR) {
      pinMode(p, OUTPUT);
      digitalWrite(p, LOW);
    }
  }
  for (uint8_t p : {ENCODER_E_A, ENCODER_E_B, ENCODER_D_A, ENCODER_D_B})
    pinMode(p, INPUT_PULLUP);
  attachInterrupt(digitalPinToInterrupt(ENCODER_E_A), encoderE, CHANGE);
  attachInterrupt(digitalPinToInterrupt(ENCODER_D_A), encoderD, CHANGE);
  for (const SensorConfig &s : SENSORES) {
    if (!s.habilitado) continue;
    pinMode(s.trig, OUTPUT);
    digitalWrite(s.trig, LOW);
    pinMode(s.echo, INPUT);
  }
  Serial.begin(115200);
}

void loop() {
  // Nenhuma leitura de ultrassom ou impressao acontece com motor ativo.
  if (movendo && (millis() - motorLigadoEm >= PULSO_MS || !Serial)) parar();
  if (armado && millis() - armadoEm >= ARMAR_MS) armado = false;
  if (!Serial) {
    parar();
    medirSensores = false;
    entradaLen = 0;
    descartarLinha = false;
    return;
  }
  lerComandos();
  if (movendo) return;
  if (medirSensores) {
    medirProximoSensor();
    if (millis() - ultimoRelatorio >= 1000) {
      ultimoRelatorio = millis();
      mostrarEncoders();
    }
  }
}

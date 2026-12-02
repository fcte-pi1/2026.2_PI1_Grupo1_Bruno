// Executa o firmware real com substitutos de GPIO, USB e relogio.
// Testa logica; nao simula eletronica, temporizacao real ou comportamento mecanico.
#include <cassert>
#include <iostream>
#include "../firmware/diagnostico/diagnostico.ino"

void parado() {
  assert(!movendo);
  assert(!armado);
  for (uint8_t p : PINOS_MOTOR) assert(duty[p] == 0);
}

void enviar(const std::string &s) {
  for (char c : s) Serial.input.push_back(c);
  while (Serial.available()) loop();
}

int main() {
  setup();
  parado();
  assert(pwmPronto);
  loop();
  assert(sonarCalls == 0);
  for (uint8_t p : {35, 36}) assert(touched[p] == GPIO_35_37_CONFIRMADOS_LIVRES);
  for (uint8_t p : {37, 38}) assert(!touched[p]);

  enviar("E+\n");
  parado();
  enviar("ARMAR\n");
  tempo += ARMAR_MS;
  enviar("D+\n");
  parado();

  enviar("ARMAR\nE+\n");
  assert(movendo && !armado);
  assert(duty[MOTOR_E1] == PWM_TESTE);
  for (uint8_t p : PINOS_MOTOR) if (p != MOTOR_E1) assert(duty[p] == 0);
  const int readsBefore = sonarCalls;
  enviar("SENSORES\nD-\nINFO\n");
  assert(movendo && sonarCalls == readsBefore);
  tempo += PULSO_MS - 1;
  loop();
  assert(movendo);
  tempo += 1;
  loop();
  parado();
  enviar("E+\n");
  parado();

  enviar("ARMAR\nD-\n");
  assert(duty[MOTOR_D2] == PWM_TESTE);
  Serial.connected = false;
  loop();
  parado();
  Serial.connected = true;
  enviar("ARMAR\nE-\nPARAR\n");
  parado();

  // Overflow do contador de milissegundos nao prolonga o pulso.
  tempo = UINT32_MAX - 100;
  enviar("ARMAR\nD+\n");
  assert(movendo);
  tempo += PULSO_MS;
  loop();
  parado();

  // Linha longa nao pode conter um comando de movimento aceito parcialmente.
  enviar("ARMAR\n" + std::string(100, 'X') + "E+\n");
  parado();
  proximoSensor = 0;
  ultimaMedida = tempo;
  enviar("SENSORES\n");
  for (int i = 0; i < 4; ++i) { tempo += INTERVALO_SONAR_MS; loop(); }
  assert(sonarCalls == readsBefore + (GPIO_35_37_CONFIRMADOS_LIVRES ? 3 : 2));
  for (uint8_t p : {35, 36}) assert(touched[p] == GPIO_35_37_CONFIRMADOS_LIVRES);
  for (uint8_t p : {37, 38}) assert(!touched[p]);
  enviar("PARAR\n");
  parado();
  assert(!medirSensores);

  // Falha parcial na configuracao PWM impede qualquer acionamento.
  for (uint8_t p : PINOS_MOTOR) attached[p] = false;
  falhaPwmPin = MOTOR_D1;
  setup();
  assert(!pwmPronto);
  for (uint8_t p : PINOS_MOTOR) assert(!attached[p]);
  enviar("ARMAR\nE+\n");
  parado();
  std::cout << "OK: partida parada, armamento unico, expiracao, parada por tempo, desconexao, PARAR, overflow, mapa dos sensores e falha PWM.\n";
}

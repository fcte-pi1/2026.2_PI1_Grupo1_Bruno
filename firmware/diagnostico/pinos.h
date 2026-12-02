#pragma once
#include <stdint.h>

// Fonte: planilha de ligacoes fornecida pelo grupo, recebida em 01/12/2026.
// Estes valores documentam a planilha; a montagem ainda precisa ser testada.
constexpr uint8_t MOTOR_E1 = 16;
constexpr uint8_t MOTOR_E2 = 17;
constexpr uint8_t MOTOR_D1 = 18;
constexpr uint8_t MOTOR_D2 = 8;
constexpr uint8_t ENCODER_E_A = 11;
constexpr uint8_t ENCODER_E_B = 12;
constexpr uint8_t ENCODER_D_A = 14;
constexpr uint8_t ENCODER_D_B = 13;

// Usuario confirmou N8R2 em 01/12/2026: flash e PSRAM Quad SPI.
// GPIO35-37 estao disponiveis nesta variante. Reavaliar se trocar o modulo.
constexpr bool GPIO_35_37_CONFIRMADOS_LIVRES = true;

struct SensorConfig {
  const char *nome;
  uint8_t trig;
  uint8_t echo;
  bool habilitado;
};
constexpr SensorConfig SENSORES[] = {
    // Usuario rastreou o sensor chamado traseiro: TRIG35, ECHO via HV1/LV1 ao GPIO36.
    {"tras_A", 35, 36, GPIO_35_37_CONFIRMADOS_LIVRES},
    // BLOQUEADO: usuario relatou ECHO direto no 37 e TRIG via HV2/LV2 no 38.
    // Corrigir fisicamente para TRIG37 e ECHO -> HV2/LV2 -> 38 antes de habilitar.
    {"frente_B_fiacao_a_corrigir", 37, 38, false},
    // Laterais corrigidas por teste fisico com o usuario em 01/12/2026.
    {"direita", 41, 42, true},
    {"esquerda", 39, 40, true},
};

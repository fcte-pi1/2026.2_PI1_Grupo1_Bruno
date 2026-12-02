#pragma once
#include <cstdint>
#include <cstring>
#include <cstdio>
#include <deque>
#include <initializer_list>
#include <string>

#define ARDUINO_ISR_ATTR
#define LOW 0
#define HIGH 1
#define OUTPUT 1
#define INPUT 0
#define INPUT_PULLUP 2
#define CHANGE 3
using portMUX_TYPE = int;
#define portMUX_INITIALIZER_UNLOCKED 0
#define portENTER_CRITICAL(x) ((void)(x))
#define portEXIT_CRITICAL(x) ((void)(x))
#define portENTER_CRITICAL_ISR(x) ((void)(x))
#define portEXIT_CRITICAL_ISR(x) ((void)(x))

static uint32_t tempo = 0;
static int duty[64] = {};
static bool touched[64] = {};
static bool attached[64] = {};
static int falhaPwmPin = -1;
static int sonarCalls = 0;
uint32_t millis() { return tempo; }
void delayMicroseconds(uint32_t) {}
void digitalWrite(uint8_t p, int) { touched[p] = true; }
void pinMode(uint8_t p, int) { touched[p] = true; }
int digitalRead(uint8_t) { return 0; }
int digitalPinToInterrupt(uint8_t p) { return p; }
void attachInterrupt(int, void (*)(), int) {}
bool ledcAttach(uint8_t p, uint32_t, uint8_t) {
  if (p == falhaPwmPin) return false;
  return attached[p] = true;
}
bool ledcWrite(uint8_t p, uint32_t d) {
  if (!attached[p]) return false;
  duty[p] = d;
  return true;
}
bool ledcDetach(uint8_t p) { attached[p] = false; return true; }
uint32_t pulseIn(uint8_t, int, uint32_t) { ++sonarCalls; return 1000; }

struct SerialFake {
  bool connected = true;
  std::deque<char> input;
  std::string output;
  void begin(int) {}
  explicit operator bool() const { return connected; }
  int available() const { return input.size(); }
  char read() { const char c = input.front(); input.pop_front(); return c; }
  void println(const char *s) { output += s; output += '\n'; }
  template <typename... T> void printf(const char *fmt, T... args) {
    char buffer[512];
    std::snprintf(buffer, sizeof(buffer), fmt, args...);
    output += buffer;
  }
} Serial;

struct EspFake {
  const char *getChipModel() const { return "ESP32-S3"; }
  unsigned getChipRevision() const { return 0; }
  unsigned getFlashChipSize() const { return 8388608; }
  unsigned getPsramSize() const { return 0; }
} ESP;

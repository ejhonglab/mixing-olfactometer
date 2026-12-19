// Just enough of Arduino to build the sketches on a computer, with simulated
// hardware behind the pins: main.cpp for selector.ino, stage.cpp for stage.ino.
#pragma once
#include <climits>
#include <cmath>
#include <cstdint>
#include <cstdlib>
#include <cstring>

#define HIGH 1
#define LOW 0
#define INPUT 0
#define OUTPUT 1
#define INPUT_PULLUP 2
class __FlashStringHelper;
#define F(text) (reinterpret_cast<const __FlashStringHelper *>(text))
#define PROGMEM
#define PSTR(text) (text)
#define pgm_read_byte(p) (*(const uint8_t *)(p))
#define pgm_read_float(p) (*(const float *)(p))
#define strcmp_P strcmp
enum { A0 = 14, A1, A2, A3, A4, A5 };

template <typename T> T min(T a, T b) { return a < b ? a : b; }
template <typename T> T max(T a, T b) { return a > b ? a : b; }
template <typename T> T constrain(T x, T a, T b) { return x < a ? a : x > b ? b : x; }

void pinMode(uint8_t pin, uint8_t mode);
void digitalWrite(uint8_t pin, uint8_t level);
int digitalRead(uint8_t pin);
int analogRead(uint8_t pin);
void delay(unsigned long ms);
void delayMicroseconds(unsigned int us);
unsigned long micros();

struct SerialPort {
  void begin(long) {}
  int available();
  int read();
  void print(const char *text);
  void print(const __FlashStringHelper *text) { print(reinterpret_cast<const char *>(text)); }
  void print(char c);
  void print(int value);
  void print(double value, int digits);
  void println(const char *text = "");
  void println(const __FlashStringHelper *text) { println(reinterpret_cast<const char *>(text)); }
  void println(int value);
  void println(double value, int digits);
};
extern SerialPort Serial;

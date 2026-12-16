// Just enough of Arduino to build selector.ino on a computer, with a
// simulated motor and encoder behind the pins.  See main.cpp.
#pragma once
#include <cmath>
#include <cstdint>
#include <cstdlib>
#include <cstring>

#define HIGH 1
#define LOW 0
#define OUTPUT 1
#define F(text) (text)
enum { A0 = 14, A1 = 15 };

void pinMode(uint8_t pin, uint8_t mode);
void digitalWrite(uint8_t pin, uint8_t level);
int analogRead(uint8_t pin);
void delay(unsigned long ms);
void delayMicroseconds(unsigned int us);

struct SerialPort {
  void begin(long) {}
  int available();
  int read();
  void print(const char *text);
  void print(char c);
  void print(int value);
  void print(double value, int digits);
  void println(const char *text);
  void println(int value);
  void println(double value, int digits);
};
extern SerialPort Serial;

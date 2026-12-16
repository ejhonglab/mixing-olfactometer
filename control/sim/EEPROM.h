#pragma once
#include <cstring>

struct EEPROMClass {
  unsigned char bytes[1024];
  EEPROMClass() { memset(bytes, 0xFF, sizeof(bytes)); }
  template <typename T> void get(int at, T &value) { memcpy(&value, bytes + at, sizeof(T)); }
  template <typename T> void put(int at, const T &value) { memcpy(bytes + at, &value, sizeof(T)); }
};
extern EEPROMClass EEPROM;

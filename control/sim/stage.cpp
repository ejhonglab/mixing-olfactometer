// Runs stage.ino on a computer, for tests: stdin and stdout are its serial
// port, and its pins lead to a simulated tray, lift, switches and two TMC2209
// drivers on the serial line.  Time is not real: delays only advance a
// counter, so a move takes no time.
//
// Lengths are in mm.  The tray counts from where its home switch (IN1) closes,
// + away from home; the head from where its up switch (IN2) closes, + down.
// Environment variables:
//   SIM_TRAY, SIM_HEAD  where they start (default 100, 10)
//   SIM_SETS, SIM_GROUP, SIM_HOME  sets, mm between groups, and how far past
//               where IN1 closes the wash rows are (5, 60, 1): where the magnets are
//   SIM_STROKE  where the head-down switch (IN3) closes (32)
//   SIM_FIT     bits: 1 the head-down switch, 2 the Hall switches are wired (3)
//   SIM_OPEN, SIM_STUCK  bits per input (IN1 is 1): never closes, always closed
//   SIM_REV     bits per motor (tray 1, lift 2): wired so DIR high goes the other way
//   SIM_TMC     "1,1": whether each driver answers on the serial line
//   SIM_JP8     1 (default): driver 2's MS1 is high, so it runs at 32 microsteps
//               unless set over the serial line
//   SIM_DRV     "0,0": what each driver's DRV_STATUS reads
// Lines on stdin that start with "!" are not passed on:
//   !push tray|lift <mm>   move it by hand, as a lost step would
//   !open <bits>, !stuck <bits>, !fit <bits>, !drv <i> <value>   change the above
//   !sim     print the simulation's state;  !time  seconds since the start
#include <Arduino.h>
#include <EEPROM.h>
#include <cstdio>
#include <string>
#include <vector>

void setup();
void loop();

SerialPort Serial;
EEPROMClass EEPROM;

static const int STEP[2] = {2, 5}, DIR[2] = {3, 6}, ENABLE[2] = {4, 7}, INPUTS[6] = {8, 9, 10, A3, A4, A5};
static double tray = 100, head = 10, group = 60, home_mm = 1, stroke = 32;
static int sets = 5, fit = 3, open_bits = 0, stuck_bits = 0, rev = 0, jp8 = 1;
static int crash = 0, unsafe = 0;
static int level[32], mode[32];
static unsigned long long now_us;
static std::string pending;

// ---- the drivers ---------------------------------------------------------
struct Driver {
  bool answers = true;
  uint32_t reg[128] = {};
  int writes = 0;
};
static Driver drv[2];
static std::vector<std::pair<unsigned long long, int>> sent, reply;  // the line's level from each time on

static int microsteps(int i) {
  const Driver &d = drv[i];
  if (d.answers && (d.reg[0x00] & 0x80)) return 256 >> ((d.reg[0x6C] >> 24) & 0x0F);
  return i == 1 && jp8 ? 32 : 8;
}

static uint8_t crc8(const uint8_t *b, int n) {
  uint8_t crc = 0;
  for (int i = 0; i < n; i++) {
    uint8_t byte = b[i];
    for (int k = 0; k < 8; k++) {
      crc = ((crc >> 7) ^ (byte & 1)) ? (uint8_t)((crc << 1) ^ 0x07) : (uint8_t)(crc << 1);
      byte >>= 1;
    }
  }
  return crc;
}

static int levelAt(const std::vector<std::pair<unsigned long long, int>> &line, double t) {
  int at = 1;
  for (auto &[time, value] : line)
    if (time <= t) at = value;
  return at;
}

// What the controller sent, from the line's levels: the first falling edge
// starts the sync byte, whose first data bit is 1, so its low is one bit long.
static void received(unsigned long long released) {
  std::vector<uint8_t> bytes;
  double bit = 0;
  for (size_t i = 0; i + 1 < sent.size(); i++)
    if (sent[i].second == 0) { bit = (double)(sent[i + 1].first - sent[i].first); break; }
  for (size_t i = 0; bit > 0 && i < sent.size(); i++) {
    if (sent[i].second != 0 || (i && sent[i - 1].second == 0)) continue;
    double start = (double)sent[i].first;
    uint8_t b = 0;
    for (int k = 0; k < 8; k++) b |= levelAt(sent, start + (k + 1.5) * bit) << k;
    bytes.push_back(b);
    // skip to the stop bit
    while (i + 1 < sent.size() && sent[i + 1].first < start + 9.5 * bit) i++;
  }
  sent.clear();
  if (bytes.size() != 4 && bytes.size() != 8) return;
  if ((bytes[0] & 0x0F) != 0x05 || bytes.back() != crc8(bytes.data(), (int)bytes.size() - 1)) return;
  int address = bytes[1], reg = bytes[2] & 0x7F;
  if (address > 1 || !drv[address].answers) return;
  Driver &d = drv[address];
  if (bytes.size() == 8) {
    if (!(bytes[2] & 0x80)) return;
    d.reg[reg] = (uint32_t)bytes[3] << 24 | (uint32_t)bytes[4] << 16 | (uint32_t)bytes[5] << 8 | bytes[6];
    d.writes++;
    return;
  }
  uint32_t value = d.reg[reg];
  if (reg == 0x02) value = d.writes & 0xFF;
  if (reg == 0x06) value = 0x21000000;
  uint8_t out[8] = {0x05, 0xFF, (uint8_t)reg, (uint8_t)(value >> 24), (uint8_t)(value >> 16), (uint8_t)(value >> 8), (uint8_t)value, 0};
  out[7] = crc8(out, 7);
  reply.clear();
  double t = (double)released + 8 * bit;  // SENDDELAY as at reset
  for (uint8_t b : out) {
    reply.push_back({(unsigned long long)t, 0});
    for (int k = 0; k < 8; k++) reply.push_back({(unsigned long long)(t + (k + 1) * bit), (b >> k) & 1});
    reply.push_back({(unsigned long long)(t + 9 * bit), 1});
    t += 10 * bit;
  }
}

// ---- the stage -----------------------------------------------------------
static bool closed(int k) {
  if (stuck_bits & (1 << k)) return true;
  if (open_bits & (1 << k)) return false;
  switch (k) {
    case 0: return tray <= 0;
    case 1: return head <= 0;
    case 2: return (fit & 1) && head >= stroke;
    default:
      if (!(fit & 2)) return false;
      for (int g = 0; g <= sets; g++)
        if (fabs(tray - (g * group - home_mm)) <= 1.5) return ((g + 1) >> (k - 3)) & 1;
      return false;
  }
}

void pinMode(uint8_t pin, uint8_t value) {
  if (pin == A2 && value == OUTPUT && mode[pin] != OUTPUT) {
    sent.clear();
    sent.push_back({now_us, level[pin]});
    reply.clear();
  }
  if (pin == A2 && value != OUTPUT && mode[pin] == OUTPUT) received(now_us);
  mode[pin] = value;
}

void digitalWrite(uint8_t pin, uint8_t value) {
  if (pin == A2 && mode[pin] == OUTPUT && value != level[pin]) sent.push_back({now_us, value});
  for (int i = 0; i < 2; i++) {
    if (pin != STEP[i] || value != HIGH || level[pin] != LOW || level[ENABLE[i]] != LOW) continue;
    bool forward = (level[DIR[i]] == HIGH) != ((rev >> i) & 1);
    double by = (forward ? 1 : -1) * (i == 0 ? 8.0 / (200.0 * microsteps(0)) : 2.0 / (200.0 * microsteps(1) * 57.0 / 11.0));
    if (i == 0) {
      if (head > 0.5) unsafe++;
      if (tray + by < -4.0 || tray + by > sets * group + 5.0) crash++;
      else tray += by;
    } else {
      if (head + by < -3.0 || head + by > stroke + 1.5) crash++;
      else head += by;
    }
  }
  level[pin] = value;
}

int digitalRead(uint8_t pin) {
  if (pin == A2) return mode[pin] == OUTPUT ? level[pin] : levelAt(reply, (double)now_us);
  for (int k = 0; k < 6; k++)
    if (pin == INPUTS[k]) return closed(k) ? LOW : HIGH;
  return level[pin];
}

int analogRead(uint8_t) { return 0; }
void delay(unsigned long ms) { now_us += 1000ull * ms; }
void delayMicroseconds(unsigned int us) { now_us += us; }
unsigned long micros() { return (unsigned long)(now_us++); }

int SerialPort::available() { return (int)pending.size(); }
int SerialPort::read() {
  int c = (unsigned char)pending[0];
  pending.erase(0, 1);
  return c;
}
void SerialPort::print(const char *text) { fputs(text, stdout); }
void SerialPort::print(char c) { fputc(c, stdout); }
void SerialPort::print(int value) { printf("%d", value); }
void SerialPort::print(double value, int digits) { printf("%.*f", digits, value); }
void SerialPort::println(const char *text) { printf("%s\n", text); fflush(stdout); }
void SerialPort::println(int value) { printf("%d\n", value); fflush(stdout); }
void SerialPort::println(double value, int digits) { printf("%.*f\n", digits, value); fflush(stdout); }

static double number(const char *name, double fallback) {
  const char *text = getenv(name);
  return text ? strtod(text, nullptr) : fallback;
}

static void pair(const char *name, unsigned long out[2]) {
  const char *text = getenv(name);
  if (!text) return;
  char *end;
  out[0] = out[1] = strtoul(text, &end, 0);
  if (*end == ',') out[1] = strtoul(end + 1, nullptr, 0);
}

int main() {
  tray = number("SIM_TRAY", tray);
  head = number("SIM_HEAD", head);
  sets = (int)number("SIM_SETS", sets);
  group = number("SIM_GROUP", group);
  home_mm = number("SIM_HOME", home_mm);
  stroke = number("SIM_STROKE", stroke);
  fit = (int)number("SIM_FIT", fit);
  open_bits = (int)number("SIM_OPEN", 0);
  stuck_bits = (int)number("SIM_STUCK", 0);
  rev = (int)number("SIM_REV", 0);
  jp8 = (int)number("SIM_JP8", 1);
  unsigned long answers[2] = {1, 1}, status[2] = {0, 0};
  pair("SIM_TMC", answers);
  pair("SIM_DRV", status);
  for (int i = 0; i < 2; i++) {
    drv[i].answers = answers[i];
    drv[i].reg[0x00] = 0x41;        // GCONF at reset
    drv[i].reg[0x6C] = 0x10000053;  // CHOPCONF at reset
    drv[i].reg[0x6F] = (uint32_t)status[i];
  }
  for (int pin = 0; pin < 32; pin++) level[pin] = HIGH;
  setup();
  char line[128];
  while (fgets(line, sizeof(line), stdin)) {
    char what[16];
    double mm;
    int i;
    unsigned long v;
    if (sscanf(line, "!push %15s %lf", what, &mm) == 2) {
      (strcmp(what, "tray") == 0 ? tray : head) += mm;
    } else if (sscanf(line, "!open %d", &i) == 1) {
      open_bits = i;
    } else if (sscanf(line, "!stuck %d", &i) == 1) {
      stuck_bits = i;
    } else if (sscanf(line, "!fit %d", &i) == 1) {
      fit = i;
    } else if (sscanf(line, "!drv %d %lu", &i, &v) == 2) {
      drv[i].reg[0x6F] = (uint32_t)v;
    } else if (strncmp(line, "!sim", 4) == 0) {
      printf("tray=%.3f head=%.3f crash=%d unsafe=%d ms=%d,%d ihold_irun=%u,%u en=%d,%d\n", tray, head, crash, unsafe, microsteps(0), microsteps(1),
             drv[0].reg[0x10], drv[1].reg[0x10], level[ENABLE[0]] == LOW, level[ENABLE[1]] == LOW);
      fflush(stdout);
    } else if (strncmp(line, "!time", 5) == 0) {
      printf("%.3f\n", now_us / 1e6);
      fflush(stdout);
    } else {
      pending += line;
      while (!pending.empty()) loop();
    }
  }
  return 0;
}

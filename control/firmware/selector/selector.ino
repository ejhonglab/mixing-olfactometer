// Controller for one or two pinch selectors (see swapping.md and control/README.md).
//
// Each selector has a stepper on a step/direction driver, and an AS5600
// magnetic encoder whose analog output gives the angle of its shaft.  The
// shaft has six positions, 60 degrees apart: 0 shuts every set of vials, and
// 1 to 5 each open one set.
//
// Serial, 115200 baud, one command per line.  Every reply is one line that
// starts with "ok" or "err":
//
//   ?        where the selectors are
//   g <n>    go to position n (0 to 5) with every selector, and check it
//   z <i>    selector i (0 or 1) is held at position 0 by its key: store that
//   o <i>    selector i is held at position 1 by its key: store which way it counts
//   n <c>    how many selectors are connected (1 or 2)
//
// The motors are only powered while they move.

#include <Arduino.h>
#include <EEPROM.h>

#define VERSION 1

// The hash of the sources (control/firmware_hash.py), defined by
// control/build_firmware.py; "-" in other builds.
#ifdef SOURCE_HASH
#define STRINGIZE_(x) #x
#define STRINGIZE(x) STRINGIZE_(x)
#define SOURCE_HASH_STR STRINGIZE(SOURCE_HASH)
#else
#define SOURCE_HASH_STR "-"
#endif
#define MAX_SELECTORS 2

// Wiring.
const uint8_t STEP_PIN[MAX_SELECTORS] = {2, 5};
const uint8_t DIR_PIN[MAX_SELECTORS] = {3, 6};
const uint8_t ENABLE_PIN[MAX_SELECTORS] = {4, 7};  // low: driver on
const uint8_t ENCODER_PIN[MAX_SELECTORS] = {A0, A1};

// Motor and driver: 200 full steps per turn, 8 microsteps.
const float DEG_PER_STEP = 360.0 / (200.0 * 8);
const unsigned int STEP_US = 4000;  // 56 degrees per second: slow, to keep vibration low
// What the encoder's output reads at 0 and at 360 degrees.
const float ADC_LOW = 0.0, ADC_HIGH = 1023.0;

const float POSITION_DEG = 60.0;
const uint8_t POSITIONS = 6;
const float TOLERANCE_DEG = 3.0;  // further than this from a position counts as between two
const float STOP_DEG = 0.5;       // stop stepping this close to the target
const int CHECK_STEPS = 48;       // look for a stall every so many steps
const unsigned int SETTLE_MS = 150;

struct Settings {
  uint16_t magic;
  uint8_t count;
  float zero[MAX_SELECTORS];       // encoder angle at position 0
  int8_t sense[MAX_SELECTORS];     // +1 or -1: which way positions count; 0 if not set
  uint8_t reversed[MAX_SELECTORS];  // motor turns the other way
  uint8_t zeroed[MAX_SELECTORS];
};
const uint16_t MAGIC = 0x5E1C;
Settings settings;

float wrap180(float deg) {
  while (deg > 180.0) deg -= 360.0;
  while (deg <= -180.0) deg += 360.0;
  return deg;
}

// Encoder angle in degrees, 0 to 360, averaged without tripping over the
// jump from 360 back to 0.
float rawAngle(uint8_t i) {
  float first = 0, sum = 0;
  const uint8_t n = 8;
  for (uint8_t k = 0; k < n; k++) {
    float deg = (analogRead(ENCODER_PIN[i]) - ADC_LOW) * 360.0 / (ADC_HIGH - ADC_LOW);
    if (k == 0) first = deg;
    sum += wrap180(deg - first);
  }
  float deg = first + sum / n;
  while (deg < 0) deg += 360.0;
  while (deg >= 360.0) deg -= 360.0;
  return deg;
}

// Angle of the shaft from position 0, counting up through positions 1, 2 ...
float angle(uint8_t i) {
  float deg = settings.sense[i] * wrap180(rawAngle(i) - settings.zero[i]);
  return deg < 0 ? deg + 360.0 : deg;
}

bool calibrated(uint8_t i) { return settings.zeroed[i] == 1 && settings.sense[i] != 0; }

// 0 to 5, or -1 if the shaft is between two positions.
int8_t position(uint8_t i) {
  if (!calibrated(i)) return -1;
  float deg = angle(i);
  int8_t nearest = (int8_t)(deg / POSITION_DEG + 0.5) % POSITIONS;
  return fabs(wrap180(deg - nearest * POSITION_DEG)) <= TOLERANCE_DEG ? nearest : -1;
}

void save() {
  settings.magic = MAGIC;
  EEPROM.put(0, settings);
}

void step(uint8_t i) {
  digitalWrite(STEP_PIN[i], HIGH);
  delayMicroseconds(10);
  digitalWrite(STEP_PIN[i], LOW);
  delayMicroseconds(STEP_US);
}

// Turns selector i the short way to ``target`` degrees.  Returns 0, or why not.
const char *moveTo(uint8_t i, float target) {
  float error = wrap180(target - angle(i));
  if (fabs(error) <= STOP_DEG) return 0;
  const float way = error > 0 ? 1.0 : -1.0;
  const char *problem = 0;
  digitalWrite(ENABLE_PIN[i], LOW);
  delay(10);
  float last = angle(i);
  long limit = (long)(fabs(error) / DEG_PER_STEP * 1.5) + 4 * CHECK_STEPS;
  int since = 0;
  bool retried = false;
  while (way * wrap180(target - angle(i)) > STOP_DEG) {
    // DIR high turns the encoder towards higher positions, unless reversed
    digitalWrite(DIR_PIN[i], ((way > 0) != (settings.reversed[i] == 1)) ? HIGH : LOW);
    step(i);
    if (--limit < 0) { problem = "took too many steps"; break; }
    if (++since < CHECK_STEPS) continue;
    float now = angle(i);
    float moved = way * wrap180(now - last);
    last = now;
    since = 0;
    if (moved < -0.5 * CHECK_STEPS * DEG_PER_STEP && !retried) {
      // it went the other way: the motor is wired the other way round
      settings.reversed[i] = settings.reversed[i] == 1 ? 0 : 1;
      save();
      retried = true;
    } else if (moved < 0.5 * CHECK_STEPS * DEG_PER_STEP) {
      problem = "stalled";
      break;
    }
  }
  delay(SETTLE_MS);
  digitalWrite(ENABLE_PIN[i], HIGH);
  delay(SETTLE_MS);
  if (!problem && fabs(wrap180(target - angle(i))) > TOLERANCE_DEG) problem = "did not stay in place";
  return problem;
}

void printState(const char *head) {
  Serial.print(head);
  int8_t all = -2;
  for (uint8_t i = 0; i < settings.count; i++) {
    int8_t here = position(i);
    all = (i == 0 || here == all) ? here : -1;
  }
  Serial.print(F(" pos="));
  if (all < 0) Serial.print('-'); else Serial.print(all);
  Serial.print(F(" a="));
  for (uint8_t i = 0; i < settings.count; i++) {
    if (i) Serial.print(',');
    Serial.print(calibrated(i) ? angle(i) : rawAngle(i), 1);
  }
  Serial.print(F(" cal="));
  for (uint8_t i = 0; i < settings.count; i++) {
    if (i) Serial.print(',');
    Serial.print(calibrated(i) ? 1 : 0);
  }
  Serial.print(F(" n="));
  Serial.print(settings.count);
  Serial.print(F(" fw="));
  Serial.print(VERSION);
  Serial.println(F(" sketch=selector src=" SOURCE_HASH_STR));
}

void fail(const char *why) {
  Serial.print(F("err "));
  Serial.println(why);
}

void failAt(int i, const char *why) {
  Serial.print(F("err selector "));
  Serial.print(i);
  Serial.print(F(": "));
  Serial.println(why);
}

void go(long n) {
  if (n < 0 || n >= POSITIONS) return fail("position must be 0 to 5");
  for (uint8_t i = 0; i < settings.count; i++)
    if (!calibrated(i)) return failAt(i, "not calibrated: send z, then o");
  for (uint8_t i = 0; i < settings.count; i++) {
    const char *problem = moveTo(i, n * POSITION_DEG);
    if (problem) return failAt(i, problem);
  }
  for (uint8_t i = 0; i < settings.count; i++)
    if (position(i) != n) return failAt(i, "is not where it should be");
  printState("ok");
}

void setZero(long i) {
  if (i < 0 || i >= settings.count) return fail("no such selector");
  settings.zero[i] = rawAngle(i);
  settings.zeroed[i] = 1;
  settings.sense[i] = 0;
  save();
  Serial.print(F("ok zero="));
  Serial.println(settings.zero[i], 1);
}

void setOne(long i) {
  if (i < 0 || i >= settings.count) return fail("no such selector");
  if (settings.zeroed[i] != 1) return failAt(i, "send z first, with the key in at position 0");
  float deg = wrap180(rawAngle(i) - settings.zero[i]);
  if (fabs(fabs(deg) - POSITION_DEG) > 2 * TOLERANCE_DEG)
    return failAt(i, "is not 60 degrees from its zero: is the key in at position 1?");
  settings.sense[i] = deg > 0 ? 1 : -1;
  save();
  Serial.print(F("ok sense="));
  Serial.println(settings.sense[i]);
}

void handle(char *line) {
  char command = line[0];
  long value = atol(line + 1);
  bool has = false;
  for (char *c = line + 1; *c; c++) if (*c >= '0' && *c <= '9') has = true;
  if (command == '?') return printState("ok");
  if (!has) return fail("expected a number after the command");
  switch (command) {
    case 'g': return go(value);
    case 'z': return setZero(value);
    case 'o': return setOne(value);
    case 'n':
      if (value < 1 || value > MAX_SELECTORS) return fail("1 or 2 selectors");
      settings.count = (uint8_t)value;
      save();
      return printState("ok");
    default: return fail("unknown command");
  }
}

void setup() {
  for (uint8_t i = 0; i < MAX_SELECTORS; i++) {
    pinMode(STEP_PIN[i], OUTPUT);
    pinMode(DIR_PIN[i], OUTPUT);
    pinMode(ENABLE_PIN[i], OUTPUT);
    digitalWrite(ENABLE_PIN[i], HIGH);
  }
  EEPROM.get(0, settings);
  if (settings.magic != MAGIC) {
    memset(&settings, 0, sizeof(settings));
    settings.count = 1;
  }
  Serial.begin(115200);
  printState("ok ready");
}

void loop() {
  static char line[24];
  static uint8_t used = 0;
  while (Serial.available()) {
    char c = Serial.read();
    if (c == '\r') continue;
    if (c != '\n') {
      if (used < sizeof(line) - 1) line[used++] = c;
      continue;
    }
    line[used] = 0;
    if (used) handle(line);
    used = 0;
  }
}

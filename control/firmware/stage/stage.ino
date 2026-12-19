// Controller for the septum-vial stage (septum_stage.md, control/README.md),
// on the driver board's selector controller in place of the selector firmware.
//
// Two steppers: the tray (STEPPER 1), which brings a group of rows under the
// head, and the lift (STEPPER 2), which pushes the head down so the needles go
// through the septa.  Positions are counted in steps from two switches: tray
// home (IN1) and head up (IN2).  Optional: head down (IN3), and three Hall
// switches (IN4 to IN6) that read the group under the head in binary
// (1 the wash rows, 2 set 1, ...; 0 between groups).
//
// Serial, 115200 baud, one command per line.  Every reply is one line that
// starts with "ok" or "err":
//
//   ?            where everything is
//   home         lift until the head is up, then find the tray's home
//   go <n>       bring group n under the head: 0 the wash rows, 1 to sets
//   down         lower the head: needles in
//   up           lift the head
//   set          list the settings; "set <name> <value>" changes one
//   defaults     back to the settings as made
//
// Nothing moves until a command asks.  The motors are only powered while
// they move.  The drivers' serial line (A2) sets their current and
// microsteps, and reads their state; a move fails if its driver does not
// answer (unless "set drivers 0": then it runs from its pins alone).

#include <Arduino.h>
#include <EEPROM.h>
#include <limits.h>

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
typedef const __FlashStringHelper *Text;

enum { TRAY, LIFT };
const uint8_t STEP_PIN[2] = {2, 5}, DIR_PIN[2] = {3, 6}, ENABLE_PIN[2] = {4, 7};  // EN low: on
const uint8_t IN_PIN[6] = {8, 9, 10, A3, A4, A5};  // pulled up, low when active
enum { HOME_SW, UP_SW, DOWN_SW };
const uint8_t UART_PIN = A2;

// Settings, stored in EEPROM: floats, then bytes.  Their names, in order:
const char NAMES[] PROGMEM =
    "tray_steps_per_mm lift_steps_per_mm group_mm home_mm lift_mm tol_mm tray_mm_s lift_mm_s "
    "sets head_down hall tray_reverse lift_reverse tray_current lift_current drivers";
enum { TRAY_SPMM, LIFT_SPMM, GROUP_MM, HOME_MM, LIFT_MM, TOL_MM, TRAY_SPEED, LIFT_SPEED, NF };
enum { SETS, HEAD_DOWN, HALL, TRAY_REVERSE, LIFT_REVERSE, TRAY_CURRENT, LIFT_CURRENT, DRIVERS, NB };
// default, least, most.  Steps per mm: 200 full steps x 8 microsteps per turn,
// over the tray's 8 mm lead, and through the lift's 5.18:1 gearbox over 2 mm.
// Currents are percent of what the driver's trimmer sets.  drivers: 1 if both
// have to answer on the serial line.
const float LIMITS[NF + NB][3] PROGMEM = {
    {200.0, 1, 100000}, {4145.5, 1, 100000}, {60.0, 1, 1000}, {1.0, 0, 50},
    {32.0, 1, 200},     {0.5, 0.01, 10},     {20.0, 0.1, 200}, {2.0, 0.05, 50},
    {5, 1, 20}, {0, 0, 1}, {0, 0, 1}, {0, 0, 1}, {0, 0, 1}, {100, 5, 100}, {60, 5, 100}, {1, 0, 1}};

struct Settings {
  uint16_t magic;
  float f[NF];
  uint8_t b[NB];
};
const uint16_t MAGIC = 0x57A7;
Settings settings;

const float RAMP_MM[2] = {2.0, 0.25};  // speeding up and slowing down
const float LIFT_MARGIN_MM = 1.0;      // a search for head up goes this much past the lift's travel
const float BACKOFF_MM[2] = {3.0, 1.0};  // a switch has to open within this, moving away from it
const unsigned int SETTLE_MS = 100;
const int SAMPLE_STEP = 32;  // read the driver's state this many steps into a move, while slow

long pos[2];       // steps from where the home switch closes: + away from home, + down
uint8_t homed;     // bit per motor: its count is good
uint8_t lost;      // bit per motor: its switch did not close where counted, since the last home
uint8_t seen;      // bit per input: has been active since power-up
uint8_t driver[2];       // 1 if it answered when last set up
uint8_t driverFlags[2];  // the low byte of DRV_STATUS, read during the last move
long hit;          // where the move's stop input became active
bool between;      // the Hall switches read a group between two groups
Text lostWhat;     // the switch that closed away from where counted, during this command
float lostOff;     // by how many mm

// ---- inputs ----------------------------------------------------------------
bool active(uint8_t k) {
  bool on = digitalRead(IN_PIN[k]) == LOW;
  if (on) seen |= 1 << k;
  return on;
}

uint8_t hallCode() { return active(3) | active(4) << 1 | active(5) << 2; }

float spmm(uint8_t m) { return settings.f[m == TRAY ? TRAY_SPMM : LIFT_SPMM]; }
long steps(uint8_t m, float mm) { return lround(mm * spmm(m)); }
float mm(uint8_t m, long s) { return s / spmm(m); }
long tol(uint8_t m) { return steps(m, settings.f[TOL_MM]); }
long groupAt(uint8_t g) { return steps(TRAY, g * settings.f[GROUP_MM] - settings.f[HOME_MM]); }

// ---- the drivers' serial line: TMC2209, half duplex on one pin -----------
const unsigned int BIT_US = 52;  // 19200 baud; the drivers find the rate from each datagram's first byte

void waitBit(unsigned long &t) {
  t += BIT_US;
  while ((long)(micros() - t) < 0) {}
}

void uartSend(const uint8_t *b, uint8_t n) {
  digitalWrite(UART_PIN, HIGH);
  pinMode(UART_PIN, OUTPUT);
  unsigned long t = micros();
  waitBit(t);
  for (uint8_t i = 0; i < n; i++) {
    digitalWrite(UART_PIN, LOW);
    waitBit(t);
    for (uint8_t k = 0; k < 8; k++) {
      digitalWrite(UART_PIN, (b[i] >> k) & 1);
      waitBit(t);
    }
    digitalWrite(UART_PIN, HIGH);
    waitBit(t);
  }
  pinMode(UART_PIN, INPUT);  // the board's 10 k pulls it up
}

bool uartReceive(uint8_t *b, uint8_t n) {
  for (uint8_t i = 0; i < n; i++) {
    unsigned long t = micros();
    while (digitalRead(UART_PIN) == HIGH)
      if (micros() - t > 3000) return false;
    t = micros() - BIT_US / 2;  // so that each wait ends in the middle of a bit
    waitBit(t);
    b[i] = 0;
    for (uint8_t k = 0; k < 8; k++) {
      waitBit(t);
      if (digitalRead(UART_PIN) == HIGH) b[i] |= 1 << k;
    }
    waitBit(t);  // the stop bit
  }
  return true;
}

// CRC8 of the TMC2209 data sheet (polynomial x^8 + x^2 + x + 1, bits taken LSB first).
uint8_t crc8(const uint8_t *b, uint8_t n) {
  uint8_t crc = 0;
  for (uint8_t i = 0; i < n; i++) {
    uint8_t byte = b[i];
    for (uint8_t k = 0; k < 8; k++) {
      crc = ((crc >> 7) ^ (byte & 1)) ? (crc << 1) ^ 0x07 : crc << 1;
      byte >>= 1;
    }
  }
  return crc;
}

enum { GCONF = 0x00, IOIN = 0x06, IHOLD_IRUN = 0x10, CHOPCONF = 0x6C, DRV_STATUS = 0x6F };
// I_scale_analog (the trimmer sets full scale), pdn_disable (the pin is the
// serial line), mstep_reg_select (microsteps from MRES), multistep_filt
const uint32_t GCONF_VALUE = 0x000001C1;
// as at reset (TOFF 3, HSTRT 5, intpol), with MRES 5: 8 microsteps
const uint32_t CHOPCONF_VALUE = 0x15000053;

void tmcWrite(uint8_t address, uint8_t reg, uint32_t value) {
  uint8_t b[8] = {0x05, address, (uint8_t)(reg | 0x80), (uint8_t)(value >> 24), (uint8_t)(value >> 16), (uint8_t)(value >> 8), (uint8_t)value, 0};
  b[7] = crc8(b, 7);
  uartSend(b, 8);
}

bool tmcRead(uint8_t address, uint8_t reg, uint32_t &value) {
  uint8_t b[8] = {0x05, address, reg, 0};
  b[3] = crc8(b, 3);
  uartSend(b, 4);
  if (!uartReceive(b, 8) || b[0] != 0x05 || b[1] != 0xFF || b[2] != reg || b[7] != crc8(b, 7)) return false;
  value = (uint32_t)b[3] << 24 | (uint32_t)b[4] << 16 | (uint32_t)b[5] << 8 | b[6];
  return true;
}

// Driver m is at address m (driver 2's MS1 bridge, JP8, closed).  Asks up to
// three times, in case of noise on the line.
void setupDriver(uint8_t m) {
  uint32_t v;
  driver[m] = 0;
  uint8_t tries = 0;
  while (!tmcRead(m, IOIN, v) || (v >> 24) != 0x21)
    if (++tries == 3) return;
  tmcWrite(m, GCONF, GCONF_VALUE);
  tmcWrite(m, CHOPCONF, CHOPCONF_VALUE);
  int run = (int)(settings.b[m == TRAY ? TRAY_CURRENT : LIFT_CURRENT] * 32L / 100) - 1;
  run = constrain(run, 0, 31);
  tmcWrite(m, IHOLD_IRUN, (uint32_t)(run / 2) | (uint32_t)run << 8 | 4UL << 16);
  driver[m] = tmcRead(m, CHOPCONF, v) && v == CHOPCONF_VALUE;
}

// ---- moving --------------------------------------------------------------
void setDir(uint8_t m, bool forward) {
  bool reversed = settings.b[m == TRAY ? TRAY_REVERSE : LIFT_REVERSE];
  digitalWrite(DIR_PIN[m], forward != reversed ? HIGH : LOW);
}

// Steps motor m to ``target`` on its count, speeding up and slowing down,
// and stops early if input ``stop`` (or -1 for none) becomes active; ``hit``
// is then where it did.  Checks every step that it is safe to go on.
// Returns 0, or why it stopped.
Text move(uint8_t m, long target, int8_t stop, float speed) {
  hit = LONG_MIN;
  between = false;
  if (target == pos[m]) return 0;
  setupDriver(m);
  if (settings.b[DRIVERS] && !driver[m])
    return m == TRAY ? F("the tray's driver does not answer on the serial line (motor supply off? JP6 or JP7 wrong for the module? or set drivers 0)")
                     : F("the lift's driver does not answer on the serial line (motor supply off? JP8 open? JP12 or JP13 wrong for the module? or set drivers 0)");
  const bool forward = target > pos[m];
  const long total = labs(target - pos[m]);
  const long vmax = constrain((long)(speed * spmm(m)), 20L, 20000L), vmin = max(10L, vmax / 10);  // steps per second
  const long ramp = constrain(steps(m, RAMP_MM[m]), 1L, 20000L);
  const long away = steps(m, BACKOFF_MM[m]), group = steps(TRAY, settings.f[GROUP_MM]), home = steps(TRAY, settings.f[HOME_MM]);
  const bool hall = m == TRAY && settings.b[HALL];
  Text problem = 0;
  driverFlags[m] = 0;
  setDir(m, forward);
  digitalWrite(ENABLE_PIN[m], LOW);
  delay(5);
  unsigned long next = micros();
  unsigned long wait = 1000000UL / vmin;
  for (long done = 0; done < total; done++) {
    if (stop >= 0 && active(stop)) {
      hit = pos[m];
      break;
    }
    if (m == TRAY) {
      if (!active(UP_SW)) { problem = F("the head left its up switch"); break; }
      if (pos[m] > away && active(HOME_SW)) { problem = F("the tray home switch is still closed away from home"); break; }
      uint8_t code = hallCode();  // also notes which Hall switches are wired, fitted or not
      if (hall && group > 0) {
        long rel = pos[m] + home;
        if (rel > 0 && rel % group == group / 2 && code != 0) between = true;
      }
    } else if (pos[m] > away && active(UP_SW)) {
      problem = F("the head-up switch is still closed with the head lowered");
      break;
    }
    if (done == SAMPLE_STEP && driver[m]) {
      uint32_t v;
      if (tmcRead(m, DRV_STATUS, v)) driverFlags[m] = (uint8_t)v;
      if (driverFlags[m] & 0x3E) { problem = F("the driver reports overheating or a short"); break; }
      next = micros();
    }
    long k = min(done, total - done);
    if (k < ramp || done == 0) wait = 1000000UL / (vmin + (vmax - vmin) * min(k, ramp) / ramp);
    while ((long)(micros() - next) < 0) {}
    next += wait;
    digitalWrite(STEP_PIN[m], HIGH);
    delayMicroseconds(5);
    digitalWrite(STEP_PIN[m], LOW);
    pos[m] += forward ? 1 : -1;
  }
  if (hit == LONG_MIN && stop >= 0 && active(stop)) hit = pos[m];
  delay(SETTLE_MS);
  digitalWrite(ENABLE_PIN[m], HIGH);
  return problem;
}

// Finds where motor m's home switch closes from the far side and counts from
// there: quickly, then back off and slowly.  Goes at most ``most`` mm.
Text seek(uint8_t m, float most) {
  const uint8_t sw = m == TRAY ? HOME_SW : UP_SW;
  const float speed = settings.f[m == TRAY ? TRAY_SPEED : LIFT_SPEED];
  homed &= ~(1 << m);
  pos[m] = 0;
  Text problem = 0;
  if (!active(sw)) {
    problem = move(m, -steps(m, most), sw, speed);
    if (problem) return problem;
    if (hit == LONG_MIN) return m == TRAY ? F("the tray home switch did not close (not connected?)") : F("the head-up switch did not close (not connected?)");
  }
  pos[m] = 0;
  problem = move(m, steps(m, BACKOFF_MM[m]) + 1, -1, speed / 4);
  if (problem) return problem;
  if (active(sw)) return m == TRAY ? F("the tray home switch stays closed") : F("the head-up switch stays closed");
  problem = move(m, -steps(m, BACKOFF_MM[m]), sw, speed / 10);
  if (problem) return problem;
  if (hit == LONG_MIN) return m == TRAY ? F("the tray home switch did not close again") : F("the head-up switch did not close again");
  pos[m] -= hit;
  homed |= 1 << m;
  return 0;
}

// ---- replies -------------------------------------------------------------
void printName(uint8_t index) {
  const char *p = NAMES;
  for (uint8_t i = 0; i < index; p++)
    if (pgm_read_byte(p) == ' ') i++;
  for (char c; (c = pgm_read_byte(p)) && c != ' '; p++) Serial.print(c);
}

int8_t nameIndex(const char *word) {
  const char *p = NAMES;
  for (int8_t i = 0; i < NF + NB; i++) {
    const char *w = word;
    while (*w && *w == (char)pgm_read_byte(p)) { w++; p++; }
    char c = pgm_read_byte(p);
    if (!*w && (c == ' ' || !c)) return i;
    while ((c = pgm_read_byte(p)) && c != ' ') p++;
    p++;
  }
  return -1;
}

void printSetting(uint8_t i) {
  printName(i);
  Serial.print('=');
  if (i < NF) Serial.print(settings.f[i], 3);
  else Serial.print((int)settings.b[i - NF]);
}

void printBits(uint8_t bits, uint8_t n) {
  for (uint8_t k = 0; k < n; k++) Serial.print((bits >> k) & 1 ? '1' : '0');
}

// The group under the head by the count, or -1.
int8_t at() {
  if (!(homed & (1 << TRAY))) return -1;
  for (uint8_t g = 0; g <= settings.b[SETS]; g++)
    if (labs(pos[TRAY] - groupAt(g)) <= tol(TRAY)) return g;
  return -1;
}

void printState(Text head) {
  Serial.print(head);
  Serial.print(F(" at="));
  int8_t g = at();
  if (g < 0) Serial.print('-'); else Serial.print((int)g);
  Serial.print(F(" head="));
  bool up = homed & (1 << LIFT);
  if (up && labs(pos[LIFT]) <= tol(LIFT)) Serial.print(F("up"));
  else if (up && labs(pos[LIFT] - steps(LIFT, settings.f[LIFT_MM])) <= tol(LIFT)) Serial.print(F("down"));
  else Serial.print('-');
  for (uint8_t m = 0; m < 2; m++) {
    Serial.print(m == TRAY ? F(" tray=") : F(" lift="));
    if (homed & (1 << m)) Serial.print(mm(m, pos[m]), 2); else Serial.print('-');
  }
  Serial.print(F(" lost="));
  printBits(lost, 2);
  Serial.print(F(" in="));
  uint8_t now = 0;
  for (uint8_t k = 0; k < 6; k++) now |= active(k) << k;
  printBits(now, 6);
  Serial.print(F(" seen="));
  printBits(seen, 6);
  Serial.print(F(" hall="));
  Serial.print((int)hallCode());
  Serial.print(F(" fitted="));
  printBits(settings.b[HEAD_DOWN] | settings.b[HALL] << 1, 2);
  Serial.print(F(" drv="));
  static const char FLAGS[] PROGMEM = "otpw ot s2ga s2gb s2vsa s2vsb ola olb ";
  for (uint8_t m = 0; m < 2; m++) {
    if (m) Serial.print(',');
    uint32_t v;
    if (!tmcRead(m, DRV_STATUS, v)) { Serial.print('-'); continue; }
    uint8_t flags = ((uint8_t)v & 0x3F) | (driverFlags[m] & 0xC0);  // open load only means something while moving
    if (!flags) { Serial.print(F("ok")); continue; }
    const char *p = FLAGS;
    bool first = true;
    for (uint8_t k = 0; k < 8; k++, p++) {
      if (flags & (1 << k)) {
        if (!first) Serial.print('+');
        first = false;
        for (char c; (c = pgm_read_byte(p)) != ' '; p++) Serial.print(c);
      } else {
        while (pgm_read_byte(p) != ' ') p++;
      }
    }
  }
  Serial.print(F(" fw="));
  Serial.print(VERSION);
  Serial.println(F(" sketch=stage src=" SOURCE_HASH_STR));
}

void fail(Text why) {
  Serial.print(F("err "));
  Serial.println(why);
}

// A switch closed away from where counted: steps were lost.  Counts from it
// again, and the command fails once it has finished.
void foundLost(uint8_t m, Text what) {
  lost |= 1 << m;
  lostWhat = what;
  lostOff = mm(m, hit);
  pos[m] -= hit;
}

// Answers a command that has finished.
void done() {
  if (!lostWhat) return printState(F("ok"));
  Serial.print(F("err lost steps: the "));
  Serial.print(lostWhat);
  Serial.print(F(" switch closed "));
  Serial.print(lostOff, 2);
  Serial.println(F(" mm from where counted; counting from it now"));
}

// ---- commands ------------------------------------------------------------
Text lift() {
  if (!(homed & (1 << LIFT))) {
    // unknown: at most the lift's travel down, or exactly that if the head-down switch says so
    float most = settings.f[LIFT_MM] + settings.f[TOL_MM] + (settings.b[HEAD_DOWN] && active(DOWN_SW) ? 0 : LIFT_MARGIN_MM);
    return seek(LIFT, most);
  }
  if (labs(pos[LIFT]) <= tol(LIFT) && active(UP_SW)) return 0;
  Text problem = move(LIFT, -tol(LIFT), UP_SW, settings.f[LIFT_SPEED]);
  if (problem) return problem;
  if (hit == LONG_MIN) return F("the head-up switch did not close where counted (steps lost, or the switch is broken)");
  if (labs(hit) > tol(LIFT)) foundLost(LIFT, F("head-up"));
  else pos[LIFT] -= hit;
  return 0;
}

void up() {
  Text problem = lift();
  if (problem) return fail(problem);
  done();
}

// The Hall switches have to read group g, if fitted.
Text checkHall(uint8_t g) {
  if (!settings.b[HALL]) return 0;
  if (between) return F("the Hall switches read a group between two groups (steps lost, or magnets misplaced)");
  uint8_t code = hallCode();
  if (code == g + 1) return 0;
  return code ? F("the Hall switches read another group (steps lost, or magnets misplaced)") : F("the Hall switches read no group (not connected?)");
}

void home() {
  lost = 0;
  homed = 0;
  Text problem = lift();
  if (!problem) {
    if (!active(UP_SW)) problem = F("the head-up switch opened");
    else problem = seek(TRAY, settings.b[SETS] * settings.f[GROUP_MM] + settings.f[HOME_MM] + 5.0);
  }
  if (!problem) problem = move(TRAY, groupAt(0), -1, settings.f[TRAY_SPEED]);
  if (!problem) problem = checkHall(0);
  if (problem) return fail(problem);
  printState(F("ok"));
}

bool headUp() { return (homed & (1 << LIFT)) && labs(pos[LIFT]) <= tol(LIFT) && active(UP_SW); }

void go(long n) {
  if (homed != 3) return fail(F("not homed: send home"));
  if (n < 0 || n > settings.b[SETS]) return fail(F("no such group"));
  if (settings.b[HALL] && n > 6) return fail(F("the Hall switches tell 7 groups apart at most"));
  if (!headUp()) return fail(F("the head is not up: send up"));
  const float speed = settings.f[TRAY_SPEED];
  Text problem = 0;
  long target = groupAt(n);
  if (target <= 0 && pos[TRAY] > tol(TRAY)) {
    // coming home: the home switch has to close where counted
    problem = move(TRAY, -tol(TRAY), HOME_SW, speed);
    if (problem) return fail(problem);
    if (hit == LONG_MIN) {
      homed &= ~(1 << TRAY);
      lost |= 1 << TRAY;
      return fail(F("the tray home switch did not close where counted (steps lost, or the switch is broken): send home"));
    }
    if (labs(hit) > tol(TRAY)) foundLost(TRAY, F("tray home"));
    else pos[TRAY] -= hit;
  }
  problem = move(TRAY, target, -1, speed);
  if (problem) return fail(problem);
  problem = checkHall(n);
  if (problem) return fail(problem);
  done();
}

void down() {
  if (homed != 3) return fail(F("not homed: send home"));
  if (at() < 0) return fail(F("no group is under the head"));
  const long travel = steps(LIFT, settings.f[LIFT_MM]);
  Text problem;
  if (settings.b[HEAD_DOWN]) {
    problem = move(LIFT, travel + tol(LIFT), DOWN_SW, settings.f[LIFT_SPEED]);
    if (problem) return fail(problem);
    if (hit == LONG_MIN) return fail(F("the head-down switch did not close (not connected?)"));
    if (labs(hit - travel) > tol(LIFT)) {
      lost |= 1 << LIFT;
      Serial.print(F("err the head-down switch closed "));
      Serial.print(mm(LIFT, hit - travel), 2);
      Serial.println(F(" mm from lift_mm (steps lost, or set lift_mm)"));
      return;
    }
  } else {
    problem = move(LIFT, travel, -1, settings.f[LIFT_SPEED]);
    if (problem) return fail(problem);
  }
  printState(F("ok"));
}

void save() {
  settings.magic = MAGIC;
  EEPROM.put(0, settings);
}

void defaults() {
  for (uint8_t i = 0; i < NF + NB; i++) {
    float v = pgm_read_float(&LIMITS[i][0]);
    if (i < NF) settings.f[i] = v; else settings.b[i - NF] = (uint8_t)v;
  }
}

void set(char *args) {
  while (*args == ' ') args++;
  if (!*args) {
    Serial.print(F("ok"));
    for (uint8_t i = 0; i < NF + NB; i++) {
      Serial.print(' ');
      printSetting(i);
    }
    Serial.println();
    return;
  }
  char *value = strchr(args, ' ');
  if (!value) return fail(F("set <name> <value>"));
  *value++ = 0;
  int8_t i = nameIndex(args);
  if (i < 0) return fail(F("no such setting"));
  char *end;
  float v = strtod(value, &end);
  if (end == value) return fail(F("expected a number"));
  if (v < pgm_read_float(&LIMITS[i][1]) || v > pgm_read_float(&LIMITS[i][2])) return fail(F("out of range"));
  if (i >= NF && v != (long)v) return fail(F("expected a whole number"));
  uint8_t sets = i == NF + SETS ? (uint8_t)v : settings.b[SETS];
  uint8_t hall = i == NF + HALL ? (uint8_t)v : settings.b[HALL];
  if (hall && sets > 6) return fail(F("the Hall switches tell 6 sets apart at most"));
  if (i < NF) settings.f[i] = v; else settings.b[i - NF] = (uint8_t)v;
  save();
  homed = 0;  // counts may no longer mean what they did
  Serial.print(F("ok "));
  printSetting(i);
  Serial.println();
}

void handle(char *line) {
  lostWhat = 0;
  char *args = strchr(line, ' ');
  if (args) *args++ = 0; else args = line + strlen(line);
  char *end;
  long n = strtol(args, &end, 10);
  if (!strcmp_P(line, PSTR("?"))) return printState(F("ok"));
  if (!strcmp_P(line, PSTR("home"))) return home();
  if (!strcmp_P(line, PSTR("up"))) return up();
  if (!strcmp_P(line, PSTR("down"))) return down();
  if (!strcmp_P(line, PSTR("set"))) return set(args);
  if (!strcmp_P(line, PSTR("go"))) {
    if (end == args) return fail(F("expected a number after go"));
    return go(n);
  }
  if (!strcmp_P(line, PSTR("defaults"))) {
    defaults();
    save();
    homed = 0;
    return printState(F("ok"));
  }
  fail(F("unknown command"));
}

void setup() {
  for (uint8_t m = 0; m < 2; m++) {
    digitalWrite(ENABLE_PIN[m], HIGH);
    pinMode(ENABLE_PIN[m], OUTPUT);
    pinMode(STEP_PIN[m], OUTPUT);
    pinMode(DIR_PIN[m], OUTPUT);
  }
  for (uint8_t k = 0; k < 6; k++) pinMode(IN_PIN[k], INPUT_PULLUP);
  pinMode(UART_PIN, INPUT);
  EEPROM.get(0, settings);
  if (settings.magic != MAGIC) defaults();
  Serial.begin(115200);
  for (uint8_t m = 0; m < 2; m++) setupDriver(m);
  printState(F("ok ready"));
}

void loop() {
  static char line[48];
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

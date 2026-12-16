// Runs selector.ino on a computer, for tests: stdin and stdout are its serial
// port, and each selector's pins lead to a simulated shaft.  Time is not real:
// delays only advance a counter, so a move takes no time.
//
// Environment variables, each a comma-separated value per selector:
//   SIM_START   angle of the shaft at the start, degrees (default 0)
//   SIM_OFFSET  what the encoder reads with the shaft at 0 (default 0)
//   SIM_SENSE   1 if the encoder counts the way the shaft turns, -1 if not
//   SIM_MOTOR   1 if DIR high turns the shaft forwards, -1 if not
//   SIM_STALL   shaft angle at which the motor gets stuck (default: never)
//   SIM_NOISE   encoder noise, ADC counts (default 1)
//   SIM_DROOP   degrees the shaft springs back when its driver is switched off
// A line "!turn <i> <deg>" on stdin turns a shaft by hand; it is not passed on.
#include <Arduino.h>
#include <EEPROM.h>
#include <cstdio>
#include <string>
#include <vector>

void setup();
void loop();

SerialPort Serial;
EEPROMClass EEPROM;

static const int STEP[2] = {2, 5}, DIR[2] = {3, 6}, ENABLE[2] = {4, 7};
static double shaft[2], offset[2], sense[2] = {1, 1}, motor[2] = {1, 1}, stall[2] = {1e9, 1e9}, noise[2] = {1, 1}, droop[2];
static int level[32];
static unsigned long long now_us;
static std::string pending;
static unsigned seed = 1;

static void values(const char *name, double *out) {
  const char *text = getenv(name);
  if (!text) return;
  double a = 0, b = 0;
  int n = sscanf(text, "%lf,%lf", &a, &b);
  if (n >= 1) out[0] = out[1] = a;
  if (n == 2) out[1] = b;
}

void pinMode(uint8_t, uint8_t) {}

void digitalWrite(uint8_t pin, uint8_t value) {
  for (int i = 0; i < 2; i++) {
    if (pin == STEP[i] && value == HIGH && level[pin] == LOW && level[ENABLE[i]] == LOW) {
      double next = shaft[i] + (level[DIR[i]] == HIGH ? 1 : -1) * motor[i] * 360.0 / 1600.0;
      bool stuck = (shaft[i] - stall[i]) * (next - stall[i]) <= 0 && stall[i] < 1e8;
      if (!stuck) shaft[i] = next;
    }
    if (pin == ENABLE[i] && value == HIGH && level[pin] == LOW) shaft[i] -= droop[i];
  }
  level[pin] = value;
}

int analogRead(uint8_t pin) {
  int i = pin - A0;
  double deg = fmod(offset[i] + sense[i] * shaft[i], 360.0);
  if (deg < 0) deg += 360.0;
  seed = seed * 1103515245u + 12345u;
  double jitter = ((seed >> 16) % 2001 / 1000.0 - 1.0) * noise[i];
  int counts = (int)lround(deg / 360.0 * 1023.0 + jitter);
  now_us += 110;
  return ((counts % 1024) + 1024) % 1024;
}

void delay(unsigned long ms) { now_us += 1000ull * ms; }
void delayMicroseconds(unsigned int us) { now_us += us; }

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

int main() {
  values("SIM_START", shaft);
  values("SIM_OFFSET", offset);
  values("SIM_SENSE", sense);
  values("SIM_MOTOR", motor);
  values("SIM_STALL", stall);
  values("SIM_NOISE", noise);
  values("SIM_DROOP", droop);
  setup();
  char line[128];
  while (fgets(line, sizeof(line), stdin)) {
    int i;
    double deg;
    if (sscanf(line, "!turn %d %lf", &i, &deg) == 2) {
      shaft[i] += deg;
      continue;
    }
    if (strncmp(line, "!time", 5) == 0) {
      printf("%.3f\n", now_us / 1e6);
      fflush(stdout);
      continue;
    }
    pending += line;
    while (!pending.empty()) loop();
  }
  return 0;
}

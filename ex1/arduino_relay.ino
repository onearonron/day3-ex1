// Arduino Relay Controller
// 시리얼 명령을 받아 핀을 제어하는 스케치
// 프로토콜: D:핀:값 (디지털), A:핀:값 (아날로그), R:핀:D/A (읽기), S:핀:각도 (서보), M:핀:모드

#include <Servo.h>

#define MAX_SERVOS 6
#define MAX_PINS 20
#define BAUD_RATE 9600

Servo servos[MAX_SERVOS];
int servoPins[MAX_SERVOS] = {-1};
int servoCount = 0;
int pinModes[MAX_PINS] = {INPUT}; // 0=INPUT, 1=OUTPUT, 2=INPUT_PULLUP

void setup() {
  Serial.begin(BAUD_RATE);
  Serial.println("READY");
}

void loop() {
  if (Serial.available()) {
    String cmd = Serial.readStringUntil('\n');
    cmd.trim();
    if (cmd.length() > 0) {
      processCommand(cmd);
    }
  }
}

void processCommand(String cmd) {
  int firstColon = cmd.indexOf(':');
  if (firstColon < 0) {
    Serial.println("E:INVALID_FORMAT");
    return;
  }

  char type = cmd.charAt(0);
  String rest = cmd.substring(firstColon + 1);

  switch (type) {
    case 'M': handleMode(rest);     break;
    case 'D': handleDigitalWrite(rest); break;
    case 'A': handleAnalogWrite(rest);  break;
    case 'R': handleRead(rest);     break;
    case 'S': handleServo(rest);    break;
    case 'P': handlePulse(rest);    break;
    default:
      Serial.println("E:UNKNOWN_CMD");
  }
}

void handleMode(String args) {
  int colon = args.indexOf(':');
  if (colon < 0) { Serial.println("E:INVALID_FORMAT"); return; }

  int pin = args.substring(0, colon).toInt();
  char mode = args.charAt(colon + 1);

  if (pin < 0 || pin >= MAX_PINS) { Serial.println("E:INVALID_PIN"); return; }

  switch (mode) {
    case 'I':
      pinMode(pin, INPUT);
      pinModes[pin] = 0;
      Serial.println("OK");
      break;
    case 'O':
      pinMode(pin, OUTPUT);
      pinModes[pin] = 1;
      Serial.println("OK");
      break;
    case 'P':
      pinMode(pin, INPUT_PULLUP);
      pinModes[pin] = 2;
      Serial.println("OK");
      break;
    default:
      Serial.println("E:INVALID_MODE");
  }
}

void handleDigitalWrite(String args) {
  int colon = args.indexOf(':');
  if (colon < 0) { Serial.println("E:INVALID_FORMAT"); return; }

  int pin = args.substring(0, colon).toInt();
  int value = args.substring(colon + 1).toInt();

  if (pin < 0 || pin >= MAX_PINS) { Serial.println("E:INVALID_PIN"); return; }

  digitalWrite(pin, value ? HIGH : LOW);
  Serial.println("OK");
}

void handleAnalogWrite(String args) {
  int colon = args.indexOf(':');
  if (colon < 0) { Serial.println("E:INVALID_FORMAT"); return; }

  int pin = args.substring(0, colon).toInt();
  int value = args.substring(colon + 1).toInt();

  if (value < 0) value = 0;
  if (value > 255) value = 255;

  analogWrite(pin, value);
  Serial.println("OK");
}

void handleRead(String args) {
  int colon = args.indexOf(':');
  if (colon < 0) { Serial.println("E:INVALID_FORMAT"); return; }

  int pin = args.substring(0, colon).toInt();
  char type = args.charAt(colon + 1);

  if (pin < 0 || pin >= MAX_PINS) { Serial.println("E:INVALID_PIN"); return; }

  if (type == 'D') {
    int val = digitalRead(pin);
    Serial.print("V:");
    Serial.println(val);
  } else if (type == 'A') {
    int val = analogRead(pin);
    Serial.print("V:");
    Serial.println(val);
  } else {
    Serial.println("E:INVALID_READ_TYPE");
  }
}

void handleServo(String args) {
  int colon = args.indexOf(':');
  if (colon < 0) { Serial.println("E:INVALID_FORMAT"); return; }

  int pin = args.substring(0, colon).toInt();
  int angle = args.substring(colon + 1).toInt();

  if (angle < 0) angle = 0;
  if (angle > 180) angle = 180;

  // 이미 해당 핀에 연결된 서보 찾기
  int idx = -1;
  for (int i = 0; i < servoCount; i++) {
    if (servoPins[i] == pin) { idx = i; break; }
  }

  if (idx < 0) {
    if (servoCount >= MAX_SERVOS) {
      Serial.println("E:MAX_SERVOS");
      return;
    }
    idx = servoCount;
    servos[idx].attach(pin);
    servoPins[idx] = pin;
    servoCount++;
  }

  servos[idx].write(angle);
  Serial.println("OK");
}

void handlePulse(String args) {
  int colon1 = args.indexOf(':');
  if (colon1 < 0) { Serial.println("E:INVALID_FORMAT"); return; }

  int pin = args.substring(0, colon1).toInt();
  String rest = args.substring(colon1 + 1);

  int colon2 = rest.indexOf(':');
  if (colon2 < 0) { Serial.println("E:INVALID_FORMAT"); return; }

  long duration = rest.substring(0, colon2).toInt();
  int value = rest.substring(colon2 + 1).toInt();

  long pulse = pulseIn(pin, value ? HIGH : LOW, duration);
  Serial.print("V:");
  Serial.println(pulse);
}

#include <Servo.h>

const int SERVO_PIN = 9;
Servo arm;
int angle = 0;

void setup() {
  pinMode(LED_BUILTIN_TX, OUTPUT);
  arm.attach(SERVO_PIN);
  Serial.begin(9600);
  Serial.println("OK:servo_sweep");
}

void loop() {
  angle = (angle + 10) % 180;
  arm.write(angle);
  delay(100);
}

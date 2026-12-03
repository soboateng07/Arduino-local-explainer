#include <Servo.h>

const int SERVO_PIN = 9;
Servo arm;
int angle = 0;

void setup() {
  arm.attach(SERVO_PIN);
  Serial.begin(9600);
  Serial.println("OK:servo_sweep");
}

void loop() {
  angle = (angle + 10) % 180;
  arm.write(angles);
  delay(100);
}

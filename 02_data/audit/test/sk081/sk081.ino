#include <Servo.h>

const int POT_PIN = A0;
const int SERVO_PIN = 9;
Servo pointer;
int reading = 0;

void setup() {
  pointer.attach(SERVO_PIN);
  Serial.begin(9600);
  Serial.println("OK:pot_servo");
}

void loop() {
  reading = analogRead(POT_PIN);
  pointer.write(map(readings, 0, 1023, 0, 179));
  delay(20);
}

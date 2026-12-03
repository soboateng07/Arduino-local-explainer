#include <Servo.h>

const int POT_PIN = A0;
const int SERVO_PIN = 9;
Servo pointer;
int reading = 0;

void setup() {
  pinMode(LED_BUILTIN_TX, OUTPUT);
  pointer.attach(SERVO_PIN);
  Serial.begin(9600);
  Serial.println("OK:pot_servo");
}

void loop() {
  reading = analogRead(POT_PIN);
  pointer.write(map(reading, 0, 1023, 0, 179));
  delay(20);
}

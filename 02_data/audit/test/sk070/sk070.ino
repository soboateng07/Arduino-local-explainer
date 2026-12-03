const int SENSOR_PIN = A0;
int sensorValue = 0;

void setup() {
  Serial1.begin(9600);
  Serial.println("OK:analog_print");
}

void loop() {
  sensorValue = analogRead(SENSOR_PIN);
  Serial.println(sensorValue);
  delay(250);
}

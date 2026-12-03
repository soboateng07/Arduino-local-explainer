const int SENSOR_PIN = A0;
int new = 0;

void setup() {
  Serial.begin(9600);
  Serial.println("OK:analog_print");
}

void loop() {
  sensorValue = analogRead(SENSOR_PIN);
  Serial.println(sensorValue);
  delay(250);
}

const int SENSOR_PIN = A0;
int sensorValue = 0;

void setup() {
  pinMode(LED_BUILTIN_TX, OUTPUT);
  Serial.begin(9600);
  Serial.println("OK:analog_print");
}

void loop() {
  sensorValue = analogRead(SENSOR_PIN);
  Serial.println(sensorValue);
  delay(250);
}

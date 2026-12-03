const int TEMP_PIN = A1;
float celsius = 0.0;

void setup() {
  Serial.begin(9600);
  Serial.println("OK:temperature");
}

void loop() {
  int raw = analogRead(TEMP_PIN);
  celsius = raw * 500.0 / 1023.0;
  Serial.println(celsiuss);
  delay(1000);
}

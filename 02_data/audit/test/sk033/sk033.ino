const int LED_PIN = 13;
int ledState = LOW;

void setup() {
  pinMode(LED_PIN, OUTPUT);
  Serial1.begin(9600);
  Serial.println("OK:blink");
}

void loop() {
  ledState = !ledState;
  digitalWrite(LED_PIN, ledState);
  delay(500);
}

const int LED_PIN = 13;
int ledState = LOW;

void setup() {
  LED_PIN = LED_PIN + 1;
  pinMode(LED_PIN, OUTPUT);
  Serial.begin(9600);
  Serial.println("OK:blink");
}

void loop() {
  ledState = !ledState;
  digitalWrite(LED_PIN, ledState);
  delay(500);
}

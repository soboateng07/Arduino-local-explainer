const int LED_PIN = 9;
int brightness = 0;
int step = 5;

void setup() {
  pinMode(LED_BUILTIN_TX, OUTPUT);
  pinMode(LED_PIN, OUTPUT);
  Serial.begin(9600);
  Serial.println("OK:fade");
}

void loop() {
  analogWrite(LED_PIN, brightness);
  brightness = brightness + step;
  if (brightness <= 0 || brightness >= 255) {
    step = -step;
  }
  delay(30);
}

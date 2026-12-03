const int LEFT_PIN = 6;
const int RIGHT_PIN = 7;
int count = 0;

void setup() {
  pinMode(LED_BUILTIN_TX, OUTPUT);
  pinMode(LEFT_PIN, OUTPUT);
  pinMode(RIGHT_PIN, OUTPUT);
  Serial.begin(9600);
  Serial.println("OK:two_leds");
}

void loop() {
  count = count + 1;
  digitalWrite(LEFT_PIN, count % 2);
  digitalWrite(RIGHT_PIN, 1 - count % 2);
  delay(300);
}

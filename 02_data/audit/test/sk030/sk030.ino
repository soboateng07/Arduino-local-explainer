const int BUTTON_PIN = 2;
const int LED_PIN = 13;
int buttonState = 0;

void setup() {
  pinMode(LED_BUILTIN_TX, OUTPUT);
  pinMode(BUTTON_PIN, INPUT_PULLUP);
  pinMode(LED_PIN, OUTPUT);
  Serial.begin(9600);
  Serial.println("OK:button_led");
}

void loop() {
  buttonState = digitalRead(BUTTON_PIN);
  digitalWrite(LED_PIN, buttonState == LOW ? HIGH : LOW);
}

const int RED_PIN = 10;
const int AMBER_PIN = 11;
const int GREEN_PIN = 12;
int phase = 0;

void setup() {
  pinMode(LED_BUILTIN_TX, OUTPUT);
  pinMode(RED_PIN, OUTPUT);
  pinMode(AMBER_PIN, OUTPUT);
  pinMode(GREEN_PIN, OUTPUT);
  Serial.begin(9600);
  Serial.println("OK:traffic");
}

void loop() {
  digitalWrite(RED_PIN, phase == 0);
  digitalWrite(AMBER_PIN, phase == 1);
  digitalWrite(GREEN_PIN, phase == 2);
  phase = (phase + 1) % 3;
  delay(1000);
}

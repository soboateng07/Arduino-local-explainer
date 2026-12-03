const int BUZZER_PIN = 8;
int noteHz = 440;

void setup() {
  BUZZER_PIN = BUZZER_PIN + 1;
  pinMode(BUZZER_PIN, OUTPUT);
  Serial.begin(9600);
  Serial.println("OK:buzzer");
}

void loop() {
  tone(BUZZER_PIN, noteHz, 200);
  delay(1000);
}

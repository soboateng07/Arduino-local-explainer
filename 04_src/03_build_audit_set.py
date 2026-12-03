"""Build the Arduino audit set: small lab sketches with one injected compile error each.

Category B errors depend on the board, its libraries or the pin sheet (board context should help).
Category I errors are plain C++ mistakes like the baseline's six (board context should not help).
Base sketches are written by the team for this study (released under CC0). Each sketch prints a
fixed serial line when it runs correctly, which the board-behaviour check reads in real mode.
The split into development and test is made once from the settings-file seed and then frozen.

Run:    python 04_src/03_build_audit_set.py
Output: 02_data/audit/{dev,test}/<id>/<id>.ino, fix.ino.txt, board.json, meta.json, and split.json
"""
import json
import random
import re
import shutil

from common import cfg, path, sha256_text, say, done, fail

LIBS = ["Servo"]  # libraries installed on the lab laptops (CHECK against `arduino-cli lib list`)

BASES = {
    "blink": dict(pins={"LED_PIN": 13}, libs=[], servo=False, var="ledState", code="""\
const int LED_PIN = 13;
int ledState = LOW;

void setup() {
  pinMode(LED_PIN, OUTPUT);
  Serial.begin(9600);
  Serial.println("OK:blink");
}

void loop() {
  ledState = !ledState;
  digitalWrite(LED_PIN, ledState);
  delay(500);
}
"""),
    "button_led": dict(pins={"BUTTON_PIN": 2, "LED_PIN": 13}, libs=[], servo=False, var="buttonState", code="""\
const int BUTTON_PIN = 2;
const int LED_PIN = 13;
int buttonState = 0;

void setup() {
  pinMode(BUTTON_PIN, INPUT_PULLUP);
  pinMode(LED_PIN, OUTPUT);
  Serial.begin(9600);
  Serial.println("OK:button_led");
}

void loop() {
  buttonState = digitalRead(BUTTON_PIN);
  digitalWrite(LED_PIN, buttonState == LOW ? HIGH : LOW);
}
"""),
    "buzzer": dict(pins={"BUZZER_PIN": 8}, libs=[], servo=False, var="noteHz", code="""\
const int BUZZER_PIN = 8;
int noteHz = 440;

void setup() {
  pinMode(BUZZER_PIN, OUTPUT);
  Serial.begin(9600);
  Serial.println("OK:buzzer");
}

void loop() {
  tone(BUZZER_PIN, noteHz, 200);
  delay(1000);
}
"""),
    "servo_sweep": dict(pins={"SERVO_PIN": 9}, libs=["Servo"], servo=True, var="angle", code="""\
#include <Servo.h>

const int SERVO_PIN = 9;
Servo arm;
int angle = 0;

void setup() {
  arm.attach(SERVO_PIN);
  Serial.begin(9600);
  Serial.println("OK:servo_sweep");
}

void loop() {
  angle = (angle + 10) % 180;
  arm.write(angle);
  delay(100);
}
"""),
    "pot_servo": dict(pins={"POT_PIN": 0, "SERVO_PIN": 9}, libs=["Servo"], servo=True, var="reading", code="""\
#include <Servo.h>

const int POT_PIN = A0;
const int SERVO_PIN = 9;
Servo pointer;
int reading = 0;

void setup() {
  pointer.attach(SERVO_PIN);
  Serial.begin(9600);
  Serial.println("OK:pot_servo");
}

void loop() {
  reading = analogRead(POT_PIN);
  pointer.write(map(reading, 0, 1023, 0, 179));
  delay(20);
}
"""),
    "analog_print": dict(pins={"SENSOR_PIN": 0}, libs=[], servo=False, var="sensorValue", code="""\
const int SENSOR_PIN = A0;
int sensorValue = 0;

void setup() {
  Serial.begin(9600);
  Serial.println("OK:analog_print");
}

void loop() {
  sensorValue = analogRead(SENSOR_PIN);
  Serial.println(sensorValue);
  delay(250);
}
"""),
    "fade": dict(pins={"LED_PIN": 9}, libs=[], servo=False, var="brightness", code="""\
const int LED_PIN = 9;
int brightness = 0;
int step = 5;

void setup() {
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
"""),
    "traffic": dict(pins={"RED_PIN": 10, "AMBER_PIN": 11, "GREEN_PIN": 12}, libs=[], servo=False, var="phase", code="""\
const int RED_PIN = 10;
const int AMBER_PIN = 11;
const int GREEN_PIN = 12;
int phase = 0;

void setup() {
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
"""),
    "temperature": dict(pins={"TEMP_PIN": 1}, libs=[], servo=False, var="celsius", code="""\
const int TEMP_PIN = A1;
float celsius = 0.0;

void setup() {
  Serial.begin(9600);
  Serial.println("OK:temperature");
}

void loop() {
  int raw = analogRead(TEMP_PIN);
  celsius = raw * 500.0 / 1023.0;
  Serial.println(celsius);
  delay(1000);
}
"""),
    "two_leds": dict(pins={"LEFT_PIN": 6, "RIGHT_PIN": 7}, libs=[], servo=False, var="count", code="""\
const int LEFT_PIN = 6;
const int RIGHT_PIN = 7;
int count = 0;

void setup() {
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
"""),
}


def line_of(code: str, needle: str) -> int:
    for i, ln in enumerate(code.splitlines(), 1):
        if needle in ln:
            return i
    return 1


# Each mutation returns (buggy_code, demo_diagnostic_template) or None when it does not apply.
def m_semicolon(b):
    code = b["code"]
    target = next(ln for ln in code.splitlines() if ln.strip().startswith("delay(") or ln.strip().startswith("Serial.println(\"OK"))
    buggy = code.replace(target, target.rstrip(";"), 1)
    nxt = line_of(buggy, target.rstrip(";")) + 1
    return buggy, f"{{f}}:{nxt}:1: error: expected ';' before '}}' token"


def m_open_brace(b):
    code = b["code"]
    if "void loop() {" not in code:
        return None
    buggy = code.replace("void loop() {", "void loop()", 1)
    return buggy, f"{{f}}:{line_of(buggy, 'void loop()') + 1}:3: error: expected initializer before '{b['code'].split('void loop() {')[1].strip().split('(')[0].split()[0]}'"


def m_keyword(b):
    v = b["var"]
    buggy = re.sub(rf"\b{v}\b", "new", b["code"], count=1)
    return buggy, f"{{f}}:{line_of(buggy, 'new')}:5: error: expected unqualified-id before 'new'"


def m_undeclared(b):
    v = b["var"]
    lines = b["code"].splitlines(keepends=True)
    idx = [i for i, ln in enumerate(lines) if v in ln and ("=" in ln or "(" in ln)]
    if len(idx) < 2:
        return None
    i = idx[-1]
    lines[i] = lines[i].replace(v, v.lower() + "s", 1)
    buggy = "".join(lines)
    return buggy, f"{{f}}:{i + 1}:3: error: '{v.lower()}s' was not declared in this scope"


def m_const_reassign(b):
    pin = next(iter(b["pins"]))
    if f"const int {pin}" not in b["code"]:
        return None
    buggy = b["code"].replace("void setup() {\n", f"void setup() {{\n  {pin} = {pin} + 1;\n", 1)
    return buggy, f"{{f}}:{line_of(buggy, pin + ' = ' + pin)}:{len(pin) + 4}: error: assignment of read-only variable '{pin}'"


def m_pin_a6(b):
    if "= A0;" not in b["code"] and "= A1;" not in b["code"]:
        return None
    pin = "A0" if "= A0;" in b["code"] else "A1"
    buggy = b["code"].replace(f"= {pin};", "= A6;", 1)
    return buggy, f"{{f}}:{line_of(buggy, 'A6')}:23: error: 'A6' was not declared in this scope"


def m_serial1(b):
    buggy = b["code"].replace("Serial.begin(9600);", "Serial1.begin(9600);", 1)
    return buggy, f"{{f}}:{line_of(buggy, 'Serial1')}:3: error: 'Serial1' was not declared in this scope"


def m_lib_header(b):
    if not b["servo"]:
        return None
    buggy = b["code"].replace("#include <Servo.h>", "#include <Sevro.h>", 1)
    return buggy, "{f}:1:10: fatal error: Sevro.h: No such file or directory"


def m_lib_api(b):
    if not b["servo"]:
        return None
    obj = re.search(r"Servo (\w+);", b["code"]).group(1)
    buggy = b["code"].replace(f"{obj}.attach(", f"{obj}.connect(", 1)
    return buggy, f"{{f}}:{line_of(buggy, '.connect(')}:{len(obj) + 4}: error: 'class Servo' has no member named 'connect'"


def m_pin_name(b):
    pin = next(iter(b["pins"]))
    short = pin.replace("_PIN", "")
    lines = b["code"].splitlines(keepends=True)
    idx = [i for i, ln in enumerate(lines) if pin in ln and "const int" not in ln]
    if not idx:
        return None
    i = idx[-1]
    lines[i] = lines[i].replace(pin, short, 1)
    buggy = "".join(lines)
    return buggy, f"{{f}}:{i + 1}:3: error: '{short}' was not declared in this scope"


def m_builtin_tx(b):
    buggy = b["code"].replace("void setup() {\n", "void setup() {\n  pinMode(LED_BUILTIN_TX, OUTPUT);\n", 1)
    return buggy, f"{{f}}:{line_of(buggy, 'LED_BUILTIN_TX')}:11: error: 'LED_BUILTIN_TX' was not declared in this scope"


MUTATIONS = {
    "I": {"semicolon": m_semicolon, "open_brace": m_open_brace, "keyword": m_keyword,
          "undeclared": m_undeclared, "const_reassign": m_const_reassign},
    "B": {"pin_a6": m_pin_a6, "serial1": m_serial1, "lib_header": m_lib_header,
          "lib_api": m_lib_api, "pin_name": m_pin_name, "builtin_tx": m_builtin_tx},
}


def board_block(c, b):
    return {"fqbn": c["compiler"]["fqbn"], "core_version": c["compiler"]["core_version"],
            "installed_libraries": LIBS, "board_pins": "Uno R3: digital 0-13, analog A0-A5, PWM 3 5 6 9 10 11, one hardware serial (Serial)",
            "pin_sheet": b["pins"], "libraries_used": b["libs"]}


def main() -> None:
    c = cfg()
    root = path(c, "audit")
    split_file = root / "split.json"
    pool = []
    for bname, b in BASES.items():
        for cat, muts in MUTATIONS.items():
            for mname, fn in muts.items():
                res = fn(b)
                if res is None:
                    continue
                buggy, diag = res
                if buggy == b["code"]:
                    fail(f"mutation {mname} did not change {bname}")
                pool.append(dict(base=bname, category=cat, mutation=mname, buggy=buggy, fixed=b["code"], diag=diag))
    say(f"  {len(pool)} candidate sketches ({sum(p['category'] == 'B' for p in pool)} B, {sum(p['category'] == 'I' for p in pool)} I)")
    rng = random.Random(c["seeds"]["audit_split"])
    rng.shuffle(pool)
    n_dev = min(c["study"]["dev_n"], len(pool) // 3)
    if split_file.exists():
        say("  split.json exists: the split is frozen. Delete it only with your supervisor's agreement.")
        frozen = json.loads(split_file.read_text(encoding="utf-8"))
    else:
        frozen = None
    for sub in ("dev", "test"):
        if (root / sub).exists():
            shutil.rmtree(root / sub)
    record = {"dev": [], "test": []}
    for k, p in enumerate(pool):
        sid = f"sk{k:03d}"  # neutral ID: the compiler message must not reveal the error type
        split = "dev" if k < n_dev else "test"
        if frozen is not None:
            split = "dev" if sid in frozen["dev"] else "test"
        d = root / split / sid
        d.mkdir(parents=True)
        (d / f"{sid}.ino").write_text(p["buggy"], encoding="utf-8")
        (d / "fix.ino.txt").write_text(p["fixed"], encoding="utf-8")
        (d / "board.json").write_text(json.dumps(board_block(c, BASES[p["base"]]), indent=2), encoding="utf-8")
        meta = {"id": sid, "kind": "arduino", "category": p["category"], "error_type": p["mutation"], "base": p["base"],
                "file": f"{sid}.ino", "fix_file": "fix.ino.txt", "expected_serial": f"OK:{p['base']}",
                "demo_diagnostic": p["diag"].replace("{f}", f"{sid}.ino"), "sha256": sha256_text(p["buggy"]),
                "source": "Team-written base sketch (CC0) with one injected error"}
        (d / "meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
        record[split].append(sid)
    if frozen is None:
        split_file.write_text(json.dumps(record, indent=2), encoding="utf-8")
    say(f"  dev {len(record['dev'])}, test {len(record['test'])}. Split frozen in {split_file.name}")
    done("python 04_src/04_compile.py")


if __name__ == "__main__":
    main()

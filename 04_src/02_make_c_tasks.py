"""Write the six C debugging tasks rebuilt from Santos & Becker (2024), section 3.2.

Task 2 is rebuilt from the corrected program printed in their Figure 1c. Tasks 1 and 3 to 6 are
re-written from the paper's one-line descriptions. Every task has one injected compile error,
a fixed version and the output the fixed program must print (the fix checker uses it).

Run:    python 04_src/02_make_c_tasks.py
Output: 02_data/c_tasks/<task>/main.c, fix.c, meta.json
"""
import json

from common import cfg, path, sha256_text, say, done

TASKS = {
    "t1_flipped_assignment": dict(
        error_type="flipped assignment",
        buggy="#include <stdio.h>\n\nint main(void) {\n    int a = 2, b = 3, c;\n    a + b = c;\n    printf(\"%d\\n\", c);\n    return 0;\n}\n",
        fixed="#include <stdio.h>\n\nint main(void) {\n    int a = 2, b = 3, c;\n    c = a + b;\n    printf(\"%d\\n\", c);\n    return 0;\n}\n",
        output="5\n"),
    "t2_const_instead_of_define": dict(
        error_type="#const instead of #define (from Figure 1c)",
        buggy="#include <stdio.h>\n\n#const PI 3.141592653589793\n\nfloat area(float radius) {\n    return PI * radius * radius;\n}\n\nint main() {\n    printf(\"The area of the circle is: %.1f\\n\", area(1.128379));\n    return 0;\n}\n",
        fixed="#include <stdio.h>\n\n#define PI 3.141592653589793\n\nfloat area(float radius) {\n    return PI * radius * radius;\n}\n\nint main() {\n    printf(\"The area of the circle is: %.1f\\n\", area(1.128379));\n    return 0;\n}\n",
        output="The area of the circle is: 4.0\n"),
    "t3_keyword_as_name": dict(
        error_type="using a keyword as a name",
        buggy="#include <stdio.h>\n\nint main(void) {\n    int union = 4;\n    int nonUnion = 6;\n    printf(\"%d\\n\", union + nonUnion);\n    return 0;\n}\n",
        fixed="#include <stdio.h>\n\nint main(void) {\n    int unionCount = 4;\n    int nonUnion = 6;\n    printf(\"%d\\n\", unionCount + nonUnion);\n    return 0;\n}\n",
        output="10\n"),
    "t4_missing_parameter": dict(
        error_type="missing parameter",
        buggy="#include <stdio.h>\n\nfloat toCelsius() {\n    return (fahrenheit - 32) * 5.0 / 9.0;\n}\n\nint main(void) {\n    printf(\"%.1f\\n\", toCelsius(212));\n    return 0;\n}\n",
        fixed="#include <stdio.h>\n\nfloat toCelsius(float fahrenheit) {\n    return (fahrenheit - 32) * 5.0 / 9.0;\n}\n\nint main(void) {\n    printf(\"%.1f\\n\", toCelsius(212));\n    return 0;\n}\n",
        output="100.0\n"),
    "t5_missing_curly_brace": dict(
        error_type="missing curly brace",
        buggy="#include <stdio.h>\n\nint square(int x)\n    return x * x;\n}\n\nint main(void) {\n    printf(\"%d\\n\", square(7));\n    return 0;\n}\n",
        fixed="#include <stdio.h>\n\nint square(int x) {\n    return x * x;\n}\n\nint main(void) {\n    printf(\"%d\\n\", square(7));\n    return 0;\n}\n",
        output="49\n"),
    "t6_reassigning_constant": dict(
        error_type="reassigning a constant",
        buggy="#include <stdio.h>\n\nint doubled(const int n) {\n    n = n * 2;\n    return n;\n}\n\nint main(void) {\n    printf(\"%d\\n\", doubled(21));\n    return 0;\n}\n",
        fixed="#include <stdio.h>\n\nint doubled(const int n) {\n    return n * 2;\n}\n\nint main(void) {\n    printf(\"%d\\n\", doubled(21));\n    return 0;\n}\n",
        output="42\n"),
}


def main() -> None:
    c = cfg()
    root = path(c, "c_tasks")
    for tid, t in TASKS.items():
        d = root / tid
        d.mkdir(parents=True, exist_ok=True)
        (d / "main.c").write_text(t["buggy"], encoding="utf-8")
        (d / "fix.c").write_text(t["fixed"], encoding="utf-8")
        meta = {"id": tid, "kind": "c", "category": "I", "error_type": t["error_type"], "file": "main.c",
                "fix_file": "fix.c", "expected_output": t["output"], "sha256": sha256_text(t["buggy"]),
                "board": None, "source": "Rebuilt from Santos & Becker (2024), section 3.2"}
        (d / "meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
        say(f"  wrote {tid}")
    done("python 04_src/03_build_audit_set.py")


if __name__ == "__main__":
    main()

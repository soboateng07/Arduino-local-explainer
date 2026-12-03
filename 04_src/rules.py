"""L2b, the objective-greedy rule: a lookup table from the first error message to a canned
explanation and, where the fix is mechanical, a one-line fix. It is a digital cheat sheet and a
comparator only. The team grows the table to the 20 most frequent errors on the development split.
"""
import re

TABLE = [
    (r"expected ';' before", "A semicolon is missing at the end of the line before the one named.", "semicolon_prev"),
    (r"was not declared in this scope", "A name is used that the sketch never declares, or it is misspelt.", None),
    (r"No such file or directory", "The #include line names a library file that is not installed or is misspelt.", None),
    (r"has no member named", "The object has no function with that name. Check the library's examples.", None),
    (r"assignment of read-only", "The value was declared const, so it cannot be changed.", None),
    (r"expected unqualified-id before", "A reserved word is being used as a name. Rename it.", None),
    (r"expected initializer before", "Something is missing just before this point, often a { or a ;.", None),
    (r"lvalue required as left operand", "The left side of = must be a variable. Swap the two sides.", None),
    (r"invalid preprocessing directive", "This # line is not a C directive. Use #define for constants.", None),
    (r"expected declaration specifiers", "A { is probably missing after the function header.", None),
    (r"undeclared \(first use", "A name is used before it is declared, often a missing parameter.", None),
    (r"expected '\{' before", "A reserved word may be used as a name, or a { is missing.", None),
]


def lookup(error: str, code: str):
    """Return (explanation, fix_line, fix_text). fix_line is None when the rule has no mechanical fix."""
    for pattern, text, action in TABLE:
        if re.search(pattern, error):
            if action == "semicolon_prev":
                m = re.search(r":(\d+):\d+:", error)
                if m:
                    lines = code.splitlines()
                    k = int(m.group(1)) - 2  # previous line, 0-based
                    while k >= 0 and not lines[k].strip():
                        k -= 1
                    if k >= 0 and not lines[k].rstrip().endswith((";", "{", "}")):
                        return text, k + 1, lines[k].rstrip() + ";"
            return text, None, None
    return "No rule matches. Ask the instructor.", None, None

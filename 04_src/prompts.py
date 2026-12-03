"""Every prompt in the study, in one place.

L4_CODE_CONTEXT is the authors' public code-context template, used word for word
(github.com/eddieantonio/project-useful-monorepo, enhance-using-llm.py; Santos et al., 2023).
Do not edit it. The main model's three variants are frozen on the development split before testing.
"""
import json

SYSTEM = "You are a helpful assistant."

L4_CODE_CONTEXT = ("Code:\n```\n{code}\n```\nOutput:\n```\n{error}\n```\n"
                   "Plain English explanation of why running the above code causes an error and how to fix the problem")

L5_ERROR_ONLY = "Plain English explanation of this error message: {error}"

_JSON_SPEC = ('Reply with JSON only, with these keys: "cause" (one sentence), "explanation" (at most three short sentences '
              'for a beginner), "hint" (one sentence that points to the fix), "fix_line" (the line number to change) and '
              '"fix_text" (the full corrected text of that line, or an empty string to delete the line).')

MAIN_VARIANTS = {
    "v1": "A first-year student's Arduino sketch failed to compile. Explain the first error for a beginner.",
    "v2": "You help beginners in an Arduino lab. Explain why this sketch does not compile, in plain words.",
    "v3": "Explain the compiler error below to a novice Arduino programmer and point to the line to change.",
}


def board_text(board: dict | None) -> str:
    if not board:
        return ""
    return ("Board:\n```\n" + json.dumps(board, indent=1) + "\n```\n")


def l4(code: str, error: str) -> str:
    return L4_CODE_CONTEXT.format(code=code, error=error)


def l5_error_only(error: str) -> str:
    return L5_ERROR_ONLY.format(error=error)


def main_prompt(code: str | None, error: str, board: dict | None, variant: str = "v1") -> str:
    """The main model (with board) and its matched comparator (board=None) share this builder,
    so they differ only by the board block. L5(ii) passes code=None."""
    parts = [MAIN_VARIANTS[variant], ""]
    if code is not None:
        parts.append("Sketch:\n```cpp\n" + code + "\n```")
    parts.append("First compiler error:\n```\n" + error + "\n```")
    b = board_text(board)
    if b:
        parts.append(b)
    parts.append(_JSON_SPEC)
    return "\n".join(parts)


GENERIC_HINT = ("Read the line number in the message, then look at that line and the line above it "
                "for a missing symbol, a misspelt name or a wrong type.")

import re
import sys
from collections import namedtuple

# token definition
Token = namedtuple("Token", ["type", "value", "line", "column"])

class LexerError(Exception):
    pass

def print_tokens(tokens):
    print("TOKENS:")
    for t in tokens:
        print(f"type={t.type:<4}  value={t.value:<10}  pos=({t.line},{t.column})")


# order matters and earlier rules have priority: implements longest-prefix matching and priority
# NUMBER must come before ID because digits are valid in both,
# and we want "500" to tokenize as NUMBER, not ID
TOKEN_SPECIFICATION = [
    ("NUMBER", r'[0-9]+(\.[0-9]+)?'),
    ("ID", r'[A-Za-z0-9_]+'),
    ("LBRACE", r'\{'),
    ("RBRACE", r'\}'),
    ("LBRACKET", r'\['),
    ("RBRACKET", r'\]'),
    ("COMMA", r','),
    ("ASSIGN", r'='),
    ("NEWLINE", r'\n'),
    ("WHITESPACE", r"[ \t\r]+"),
    ("MISMATCH", r".")
]

# single compiled regex so the input is scanned left-to-right in one pass
master_pattern = re.compile(
    "|".join(f"(?P<{name}>{pattern})" for name, pattern in TOKEN_SPECIFICATION)
)

def tokenize(code):
    tokens = []
    line_num = 1
    line_start = 0

    for match in master_pattern.finditer(code):
        kind = match.lastgroup
        value = match.group()
        column = match.start() - line_start + 1

        if kind == "WHITESPACE":
            continue

        if kind == "NEWLINE":
            tokens.append(Token(kind, value, line_num, column))
            line_num += 1
            line_start = match.end()
            continue

        if kind == "MISMATCH":
            raise SyntaxError(
                f"Unexpected character {value!r} at line {line_num}, column {column}"
            )

        tokens.append(Token(kind, value, line_num, column))

    return tokens


def main():
    if len(sys.argv) != 2:
        print("Usage: python lexer.py <source_file>")
        sys.exit(1)

    filename = sys.argv[1]

    try:
        with open(filename, "r", encoding="utf-8") as f:
            code = f.read()
    except FileNotFoundError:
        print(f"Error: file '{filename}' not found.")
        sys.exit(1)

    try:
        tokens = tokenize(code)
    except SyntaxError as e:
        print("Lexical error:", e)
        sys.exit(1)

    for token in tokens:
        print(f"{token.type:<15} {token.value:<15} (line {token.line}, col {token.column})")


if __name__ == "__main__":
    main()

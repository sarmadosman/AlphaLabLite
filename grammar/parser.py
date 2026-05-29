from typing import Any, Dict, Tuple, List

from grammar.lexer import Token


class ParseError(Exception):
    pass


class AlphaBotParser:
    EPS = "ε"

    def __init__(self) -> None:
        # parse table is of the form (NonTerminal, lookahead) -> production (list of symbols)
        # productions are lists of symbols using "ε" to mean empty
        self.table: Dict[Tuple[str, str], List[str]] = {}

        # building LL(1) table based on the grammar
        self._build_table()

        self.nonterminals = {
            "program", "statement", "call", "optional_args",
            "args", "args_tail", "ARG"
        }

        self.terminals = {
            "NUMBER", "ID", "LBRACE", "RBRACE",
            "LBRACKET", "RBRACKET", "COMMA", "ASSIGN",
            "NEWLINE", "$"
        }

    def _add(self, A: str, a: str, rhs: List[str]) -> None:
        key = (A, a)
        
        if key in self.table and self.table[key] != rhs:
            raise ValueError(f"Conflict in parse table at {key}: "
                             f"{self.table[key]} vs {rhs}")
            
        self.table[key] = rhs

    def _build_table(self) -> None:
       # program = statement program | ε
       self._add("program", "ID", ["statement", "program"])
       self._add("program", "$", [self.EPS])

       # statement = ID ASSIGN call NEWLINE
       self._add("statement", "ID", ["ID", "ASSIGN", "call", "NEWLINE"])

       # call = ID "{" [args] "}" "{" [args] "}" 
       self._add("call", "ID", ["ID", "LBRACE", "optional_args", "RBRACE", "LBRACE", "optional_args", "RBRACE"])
       
       # optional_args = args | ε
       self._add("optional_args", "ID", ["args"])
       self._add("optional_args", "NUMBER", ["args"])
       self._add("optional_args", "RBRACE", [self.EPS])
       
       # args =  ARG args_tail 
       self._add("args", "ID", ["ARG", "args_tail"])
       self._add("args", "NUMBER", ["ARG", "args_tail"])

       # args_tail = COMMA ARG args_tail | ε
       self._add("args_tail", "COMMA", ["COMMA", "ARG", "args_tail"])
       self._add("args_tail", "RBRACE", [self.EPS])

       # ARG = ID | NUMBER
       self._add("ARG", "ID", ["ID"])
       self._add("ARG", "NUMBER", ["NUMBER"])

    def parse(self, tokens: List[Token], trace: bool = False) -> None:
        # Table-driven LL(1) parse - implemented using stack and lookahead token

        tokens = list(tokens)
        if not tokens or tokens[-1].type != "$":
            tokens.append(Token("$", "$", -1, -1))
        
        stack: List[str] = ["$", "program"]
        i = 0

        def lookahead() -> str:
            return tokens[i].type

        while stack:
            top = stack.pop()
            la = lookahead()

            if trace:
                remaining = " ".join(t.type for t in tokens[i:])
                print(f"STACK_TOP={top:>4}  LOOKAHEAD={la:>4}  REMAINING={remaining}")

            # terminal or end marker
            if top in self.terminals:
                if top == la:
                    i += 1
                else:
                    tok = tokens[i]
                    raise ParseError(
                        f"Expected {top}, got {tok.type} ({tok.value!r}) at position {tok.line}:{tok.column}"
                    )
                continue

            # epsilon
            if top == self.EPS:
                continue

            # nonterminal
            if top in self.nonterminals:
                prod = self.table.get((top, la))
                if prod is None:
                    tok = tokens[i]
                    expected = sorted({a for (A, a) in self.table.keys() if A == top})
                    raise ParseError(
                        f"No rule for {top} with lookahead {tok.type} ({tok.value!r}) at position {tok.line}:{tok.column}. "
                        f"Expected one of: {expected}"
                    )

                # push RHS in reverse (skip ε)
                if len(prod) == 1 and prod[0] == self.EPS:
                    continue
                for sym in reversed(prod):
                    stack.append(sym)
                continue

            raise ParseError(f"Unknown grammar symbol on stack: {top}")

        # if stack is empty we should have consumed '$'
        if tokens[i - 1].type != "$":
            tok = tokens[i]
            raise ParseError(f"Extra input starting at {tok.value!r} (token {tok.type}) at position {tok.line}:{tok.column}")

    def build_ast(self, tokens: List[Token]):
        # Validate the input with the LL(1) parser first so _AstBuilder can assume the token stream is correct
        # then build AST
        toks = list(tokens)
        if not toks or toks[-1].type != "$":
            toks.append(Token("$", "$", -1, -1))
        self.parse(toks)
        return _AstBuilder(toks).parse_program()

class _AstBuilder:
    def __init__(self, tokens: List[Token]) -> None:
        self.tokens = tokens
        self.i = 0

    def current(self) -> Token:
        return self.tokens[self.i]

    def match(self, token_type: str) -> bool:
        if self.current().type == token_type:
            self.i += 1
            return True
        return False

    def expect(self, token_type: str) -> Token:
        token = self.current()
        if token.type != token_type:
            raise ParseError(
                f"Expected {token_type}, got {token.type} ({token.value!r}) "
                f"at position {token.line}:{token.column}"
            )
        self.i += 1
        return token

    def parse_program(self) -> List[Dict[str, Any]]:
        program = []
        while self.current().type != "$":
            program.append(self.parse_statement())

        self.expect("$")
        return program

    def parse_statement(self) -> Dict[str, Any]:
        output = self.expect("ID").value
        self.expect("ASSIGN")

        function = self.expect("ID").value

        self.expect("LBRACE")
        configs = self.parse_args()
        self.expect("RBRACE")

        self.expect("LBRACE")
        inputs = self.parse_args()
        self.expect("RBRACE")

        self.expect("NEWLINE")

        return {
            "output": output,
            "function": function,
            "configs": configs,
            "inputs": inputs,
        }

    def parse_args(self) -> List[str]:
        args = []
        if self.current().type == "RBRACE":
            return args

        args.append(self.parse_arg())
        while self.match("COMMA"):
            args.append(self.parse_arg())

        return args

    def parse_arg(self) -> str:
        token = self.current()
        if token.type not in {"ID", "NUMBER"}:
            raise ParseError(
                f"Expected argument, got {token.type} ({token.value!r}) "
                f"at position {token.line}:{token.column}"
            )

        self.i += 1
        return token.value


def build_ast(tokens: List[Token]) -> List[Dict[str, Any]]:
    return AlphaBotParser().build_ast(tokens)

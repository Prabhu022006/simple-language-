#!/usr/bin/env python3
"""
EasyLang — a tiny, beginner-friendly programming language.

Supports:
  - variables:   let x = 5
  - printing:    print x, "hello", x + 1
  - conditions:  if / elif / else
  - loops:       for i = 1 to 10 { ... }   and   while cond { ... }
  - arithmetic:  + - * / %
  - comparisons: == != < > <= >=
  - logic:       and, or
  - comments:    # this is a comment

Usage:
    python interpreter.py path/to/program.ez
"""

import sys
import re

# ---------------------------------------------------------------------------
# 1. LEXER — turns source text into a flat list of tokens
# ---------------------------------------------------------------------------

KEYWORDS = {
    'let', 'print', 'if', 'elif', 'else',
    'while', 'for', 'to', 'step', 'and', 'or', 'true', 'false',
}

TOKEN_SPEC = [
    ('NUMBER',   r'\d+(\.\d+)?'),
    ('STRING',   r'"([^"\\]|\\.)*"'),
    ('ID',       r'[A-Za-z_][A-Za-z0-9_]*'),
    ('EQEQ',     r'=='),
    ('NEQ',      r'!='),
    ('LE',       r'<='),
    ('GE',       r'>='),
    ('OP',       r'[+\-*/%=<>(),{}]'),
    ('COMMENT',  r'\#[^\n]*'),
    ('NEWLINE',  r'\n'),
    ('SKIP',     r'[ \t\r]+'),
    ('MISMATCH', r'.'),
]

MASTER_PATTERN = re.compile('|'.join(f'(?P<{name}>{pattern})' for name, pattern in TOKEN_SPEC))


class Token:
    __slots__ = ('type', 'value', 'line')

    def __init__(self, type_, value, line):
        self.type = type_
        self.value = value
        self.line = line

    def __repr__(self):
        return f'Token({self.type!r}, {self.value!r}, line={self.line})'


def tokenize(source):
    tokens = []
    line = 1
    for match in MASTER_PATTERN.finditer(source):
        kind = match.lastgroup
        text = match.group()

        if kind == 'NUMBER':
            value = float(text) if '.' in text else int(text)
            tokens.append(Token('NUMBER', value, line))
        elif kind == 'STRING':
            tokens.append(Token('STRING', text[1:-1], line))
        elif kind == 'ID':
            if text in KEYWORDS:
                tokens.append(Token(text, text, line))
            else:
                tokens.append(Token('ID', text, line))
        elif kind in ('EQEQ', 'NEQ', 'LE', 'GE'):
            tokens.append(Token(kind, text, line))
        elif kind == 'OP':
            tokens.append(Token(text, text, line))  # token type IS the symbol, e.g. '+', '{', '='
        elif kind == 'COMMENT':
            continue
        elif kind == 'NEWLINE':
            tokens.append(Token('NEWLINE', '\n', line))
            line += 1
        elif kind == 'SKIP':
            continue
        elif kind == 'MISMATCH':
            raise SyntaxError(f'Unexpected character {text!r} on line {line}')

    tokens.append(Token('EOF', None, line))
    return tokens


# ---------------------------------------------------------------------------
# 2. PARSER — recursive-descent parser producing a simple tuple-based AST
# ---------------------------------------------------------------------------

class ParseError(Exception):
    pass


class Parser:
    def __init__(self, tokens):
        self.tokens = tokens
        self.pos = 0

    def peek(self):
        return self.tokens[self.pos]

    def advance(self):
        tok = self.tokens[self.pos]
        self.pos += 1
        return tok

    def check(self, type_):
        return self.peek().type == type_

    def expect(self, type_):
        if self.check(type_):
            return self.advance()
        tok = self.peek()
        raise ParseError(f'Line {tok.line}: expected {type_!r} but found {tok.type!r} ({tok.value!r})')

    def skip_newlines(self):
        while self.check('NEWLINE'):
            self.advance()

    # ---- statements ----

    def parse_program(self, terminators=('EOF',)):
        stmts = []
        self.skip_newlines()
        while self.peek().type not in terminators:
            stmts.append(self.parse_statement())
            self.skip_newlines()
        return stmts

    def parse_statement(self):
        t = self.peek().type
        if t == 'let':
            return self.parse_let()
        if t == 'print':
            return self.parse_print()
        if t == 'if':
            return self.parse_if()
        if t == 'while':
            return self.parse_while()
        if t == 'for':
            return self.parse_for()
        tok = self.peek()
        raise ParseError(f'Line {tok.line}: unexpected token {tok.type!r}')

    def parse_block(self):
        self.expect('{')
        self.skip_newlines()
        stmts = self.parse_program(terminators=('}',))
        self.expect('}')
        return stmts

    def parse_let(self):
        self.expect('let')
        name = self.expect('ID').value
        self.expect('=')
        expr = self.parse_expr()
        return ('let', name, expr)

    def parse_print(self):
        self.expect('print')
        exprs = [self.parse_expr()]
        while self.check(','):
            self.advance()
            exprs.append(self.parse_expr())
        return ('print', exprs)

    def parse_if(self):
        self.expect('if')
        cond = self.parse_expr()
        body = self.parse_block()
        branches = [(cond, body)]

        self.skip_newlines()
        while self.check('elif'):
            self.advance()
            c = self.parse_expr()
            b = self.parse_block()
            branches.append((c, b))
            self.skip_newlines()

        else_body = None
        if self.check('else'):
            self.advance()
            else_body = self.parse_block()

        return ('if', branches, else_body)

    def parse_while(self):
        self.expect('while')
        cond = self.parse_expr()
        body = self.parse_block()
        return ('while', cond, body)

    def parse_for(self):
        self.expect('for')
        var = self.expect('ID').value
        self.expect('=')
        start = self.parse_expr()
        self.expect('to')
        end = self.parse_expr()
        step = None
        if self.check('step'):
            self.advance()
            step = self.parse_expr()
        body = self.parse_block()
        return ('for', var, start, end, step, body)

    # ---- expressions (precedence climbing) ----

    def parse_expr(self):
        return self.parse_or()

    def parse_or(self):
        left = self.parse_and()
        while self.check('or'):
            self.advance()
            left = ('binop', 'or', left, self.parse_and())
        return left

    def parse_and(self):
        left = self.parse_comparison()
        while self.check('and'):
            self.advance()
            left = ('binop', 'and', left, self.parse_comparison())
        return left

    def parse_comparison(self):
        left = self.parse_addition()
        while self.peek().type in ('EQEQ', 'NEQ', '<', '>', 'LE', 'GE'):
            op = self.advance().type
            left = ('binop', op, left, self.parse_addition())
        return left

    def parse_addition(self):
        left = self.parse_term()
        while self.peek().type in ('+', '-'):
            op = self.advance().type
            left = ('binop', op, left, self.parse_term())
        return left

    def parse_term(self):
        left = self.parse_unary()
        while self.peek().type in ('*', '/', '%'):
            op = self.advance().type
            left = ('binop', op, left, self.parse_unary())
        return left

    def parse_unary(self):
        if self.check('-'):
            self.advance()
            return ('unary', '-', self.parse_unary())
        return self.parse_primary()

    def parse_primary(self):
        t = self.peek()
        if t.type == 'NUMBER':
            self.advance()
            return ('num', t.value)
        if t.type == 'STRING':
            self.advance()
            return ('str', t.value)
        if t.type == 'true':
            self.advance()
            return ('bool', True)
        if t.type == 'false':
            self.advance()
            return ('bool', False)
        if t.type == 'ID':
            self.advance()
            return ('var', t.value)
        if t.type == '(':
            self.advance()
            expr = self.parse_expr()
            self.expect(')')
            return expr
        raise ParseError(f'Line {t.line}: unexpected token {t.type!r} in expression')


# ---------------------------------------------------------------------------
# 3. INTERPRETER — walks the AST and executes it
# ---------------------------------------------------------------------------

class EasyLangRuntimeError(Exception):
    pass


class Interpreter:
    def __init__(self):
        self.env = {}

    def run(self, statements):
        for stmt in statements:
            self.exec_stmt(stmt)

    def exec_stmt(self, stmt):
        kind = stmt[0]

        if kind == 'let':
            _, name, expr = stmt
            self.env[name] = self.eval_expr(expr)

        elif kind == 'print':
            _, exprs = stmt
            print(' '.join(self.stringify(self.eval_expr(e)) for e in exprs))

        elif kind == 'if':
            _, branches, else_body = stmt
            for cond, body in branches:
                if self.truthy(self.eval_expr(cond)):
                    self.run(body)
                    return
            if else_body is not None:
                self.run(else_body)

        elif kind == 'while':
            _, cond, body = stmt
            while self.truthy(self.eval_expr(cond)):
                self.run(body)

        elif kind == 'for':
            _, var, start_e, end_e, step_e, body = stmt
            i = self.eval_expr(start_e)
            end = self.eval_expr(end_e)
            step = self.eval_expr(step_e) if step_e is not None else 1
            if step == 0:
                raise EasyLangRuntimeError("for-loop step cannot be 0")
            if step > 0:
                while i <= end:
                    self.env[var] = i
                    self.run(body)
                    i += step
            else:
                while i >= end:
                    self.env[var] = i
                    self.run(body)
                    i += step

        else:
            raise EasyLangRuntimeError(f'Unknown statement type: {kind}')

    def eval_expr(self, node):
        kind = node[0]

        if kind == 'num':
            return node[1]
        if kind == 'str':
            return node[1]
        if kind == 'bool':
            return node[1]
        if kind == 'var':
            name = node[1]
            if name not in self.env:
                raise EasyLangRuntimeError(f'Undefined variable: {name}')
            return self.env[name]
        if kind == 'unary':
            return -self.eval_expr(node[2])
        if kind == 'binop':
            _, op, left, right = node
            if op == 'and':
                return self.truthy(self.eval_expr(left)) and self.truthy(self.eval_expr(right))
            if op == 'or':
                return self.truthy(self.eval_expr(left)) or self.truthy(self.eval_expr(right))
            return self.apply_op(op, self.eval_expr(left), self.eval_expr(right))

        raise EasyLangRuntimeError(f'Unknown expression type: {kind}')

    def apply_op(self, op, lv, rv):
        if op == '+':
            if isinstance(lv, str) or isinstance(rv, str):
                return self.stringify(lv) + self.stringify(rv)
            return lv + rv
        if op == '-':
            return lv - rv
        if op == '*':
            return lv * rv
        if op == '/':
            if rv == 0:
                raise EasyLangRuntimeError('Division by zero')
            return lv / rv
        if op == '%':
            if rv == 0:
                raise EasyLangRuntimeError('Modulo by zero')
            return lv % rv
        if op == 'EQEQ':
            return lv == rv
        if op == 'NEQ':
            return lv != rv
        if op == '<':
            return lv < rv
        if op == '>':
            return lv > rv
        if op == 'LE':
            return lv <= rv
        if op == 'GE':
            return lv >= rv
        raise EasyLangRuntimeError(f'Unknown operator: {op}')

    @staticmethod
    def truthy(value):
        if isinstance(value, bool):
            return value
        if isinstance(value, (int, float)):
            return value != 0
        if isinstance(value, str):
            return len(value) > 0
        return bool(value)

    @staticmethod
    def stringify(value):
        if isinstance(value, bool):
            return 'true' if value else 'false'
        if isinstance(value, float) and value.is_integer():
            return str(int(value))
        return str(value)


# ---------------------------------------------------------------------------
# 4. ENTRY POINT
# ---------------------------------------------------------------------------

def run_file(path):
    with open(path, 'r') as f:
        source = f.read()
    tokens = tokenize(source)
    ast = Parser(tokens).parse_program()
    Interpreter().run(ast)


def main():
    if len(sys.argv) != 2:
        print('Usage: python interpreter.py <program.ez>')
        sys.exit(1)
    try:
        run_file(sys.argv[1])
    except (SyntaxError, ParseError, EasyLangRuntimeError) as e:
        print(f'EasyLang error: {e}')
        sys.exit(1)


if __name__ == '__main__':
    main()

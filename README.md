# EasyLang

A tiny, beginner-friendly programming language with variables, loops, and
conditions — plus a tree-walking interpreter written in pure Python
(no external dependencies).

EasyLang is intentionally minimal: if you already know basic math and have
seen any C-like language before, you can read and write EasyLang programs
in about five minutes.

## Language Reference

### Variables
```
let x = 5
let name = "Alice"
let x = x + 1        # `let` also reassigns an existing variable
```

### Printing
```
print "Hello, world!"
print x
print "x is", x, "and doubled is", x * 2
```

### Conditions
```
if x > 10 {
    print "big"
} elif x > 0 {
    print "small positive"
} else {
    print "zero or negative"
}
```

### Loops
```
# counts from 1 to 10 (inclusive)
for i = 1 to 10 {
    print i
}

# counts down using an explicit step
for i = 10 to 1 step -1 {
    print i
}

while x > 0 {
    print x
    let x = x - 1
}
```

### Operators
| Type       | Operators                     |
|------------|--------------------------------|
| Arithmetic | `+` `-` `*` `/` `%`            |
| Comparison | `==` `!=` `<` `>` `<=` `>=`    |
| Logical    | `and` `or`                     |

### Comments
```
# anything after a # is ignored
```

That's the entire language — no functions, no classes, no imports. It's
designed to be learned in one sitting while still being expressive enough
for real algorithms (see the examples below).

## Project Structure
```
easylang/
├── interpreter.py       # lexer + parser + interpreter (single file, ~350 lines)
├── examples/
│   ├── fizzbuzz.ez       # for-loop + if/elif/else + modulo
│   ├── factorial.ez      # while-loop + variables
│   └── fibonacci.ez      # while-loop + variable reassignment
└── screenshots/          # output of each program actually running
    ├── fizzbuzz_output.png
    ├── factorial_output.png
    └── fibonacci_output.png
```

## Running a Program
Requires Python 3.6+, no other dependencies.

```bash
python3 interpreter.py examples/fizzbuzz.ez
python3 interpreter.py examples/factorial.ez
python3 interpreter.py examples/fibonacci.ez
```

## Example Output

**FizzBuzz** (`examples/fizzbuzz.ez`)

![FizzBuzz output](screenshots/fizzbuzz_output.png)

**Factorial** (`examples/factorial.ez`)

![Factorial output](screenshots/factorial_output.png)

**Fibonacci** (`examples/fibonacci.ez`)

![Fibonacci output](screenshots/fibonacci_output.png)

## How the Interpreter Works
`interpreter.py` is a classic three-stage interpreter, all in one file for
readability:

1. **Lexer** (`tokenize`) — turns raw source text into a flat list of
   tokens (numbers, strings, identifiers, keywords, symbols) using a single
   combined regular expression.
2. **Parser** (`Parser`) — a recursive-descent parser that turns the token
   list into a simple tuple-based AST, with standard operator precedence
   (`or` → `and` → comparisons → `+ -` → `* / %` → unary `-`).
3. **Interpreter** (`Interpreter`) — walks the AST directly and executes it,
   keeping variables in a single dictionary (`self.env`).

There's no bytecode or compilation step — it's a straightforward tree-walking
interpreter, which keeps the implementation short and easy to follow end to
end.

## Technologies Used
Python 3 (standard library only — `re` and `sys`)

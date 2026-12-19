# testbite

testbite checks whether the tests for a Python file can fail.

It makes one small deliberate error at a time in your source file (a `<` becomes `<=`, `ddof=1` becomes `ddof=0`, a constant moves by one). After each change it runs your test command on a copy of the project. If the tests still pass, the error "survived": nothing in your tests noticed it. The survivors are the places where a passing test suite tells you little.

This is mutation testing, an old idea. This prototype is the first small step toward a version that works on one code change at a time, for review.

Standard library only. Python 3.10 or newer. Apache-2.0.

## Install

```
python -m pip install .
```

## Use

```
testbite SOURCE_FILE --test-cmd "python -m unittest discover -s tests" [--json report.json] [--timeout 60]
```

Run it from the project folder. `SOURCE_FILE` must be inside that folder. testbite first runs your tests on the unchanged code and stops if they fail.

For each mutant it prints a row in a Markdown table, then a count line. It exits 1 if any mutant survived and 0 if none did, so CI can use it. A test run that hits `--timeout` counts as killed and is labelled `timeout`.

Mutations: comparison swaps (`<`/`<=`, `>`/`>=`, `==`/`!=`), arithmetic swaps (`+`/`-`, `*`/`/`), integer constants plus or minus one, `axis=0`/`axis=1` and `ddof=0`/`ddof=1` keyword values, and `True`/`False`.

## Example

`examples/stats/stats.py` has three small functions. Two test files check them: `test_weak.py` only checks that the result is a float. `test_strong.py` checks known values.

Weak tests, run from `examples/stats`:

```
$ testbite stats.py --test-cmd "python -m unittest tests.test_weak"
| line | original | mutant | result |
|---:|---|---|---|
| 5 | `x * w` | `x / w` | survived |
| 5 | `sum((x * w for x, w in zip(xs, ws))) / sum(ws)` | `sum((x * w for x, w in zip(xs, ws))) * sum(ws)` | survived |
| 8 | `1` | `2` | survived |
| 8 | `1` | `0` | survived |
| 9 | `len(xs) <= ddof` | `len(xs) < ddof` | survived |
| 11 | `sum(xs) / len(xs)` | `sum(xs) * len(xs)` | survived |
| 12 | `x - m` | `x + m` | survived |
| 12 | `2` | `3` | survived |
| 12 | `2` | `1` | killed |
| 12 | `len(xs) - ddof` | `len(xs) + ddof` | survived |
| 12 | `sum(((x - m) ** 2 for x in xs)) / (len(xs) - ddof)` | `sum(((x - m) ** 2 for x in xs)) * (len(xs) - ddof)` | survived |
| 16 | `ddof=1` | `ddof=0` | survived |

12 mutants, 1 killed, 11 survived
exit=1
```

Strong tests:

```
$ testbite stats.py --test-cmd "python -m unittest tests.test_strong"
| line | original | mutant | result |
|---:|---|---|---|
| 5 | `x * w` | `x / w` | killed |
| 5 | `sum((x * w for x, w in zip(xs, ws))) / sum(ws)` | `sum((x * w for x, w in zip(xs, ws))) * sum(ws)` | killed |
| 8 | `1` | `2` | killed |
| 8 | `1` | `0` | killed |
| 9 | `len(xs) <= ddof` | `len(xs) < ddof` | killed |
| 11 | `sum(xs) / len(xs)` | `sum(xs) * len(xs)` | killed |
| 12 | `x - m` | `x + m` | killed |
| 12 | `2` | `3` | killed |
| 12 | `2` | `1` | killed |
| 12 | `len(xs) - ddof` | `len(xs) + ddof` | killed |
| 12 | `sum(((x - m) ** 2 for x in xs)) / (len(xs) - ddof)` | `sum(((x - m) ** 2 for x in xs)) * (len(xs) - ddof)` | killed |
| 16 | `ddof=1` | `ddof=0` | killed |

12 mutants, 12 killed, 0 survived
exit=0
```

The line numbers and expressions come from `ast.unparse`, so they show the code as the tool rewrote it, not your original layout.

## Self-check

```
python -m unittest
```

It runs testbite on the example twice. The weak tests must leave at least one survivor. The strong tests must leave none.

## Limits

- One source file at a time.
- No git diff mode: it mutates the whole file, not only the changed lines.
- No detection of equivalent mutants. Some changes cannot alter any result a test could see, and those show as survivors.
- Mutants run one after another, each in a full copy of the project folder. Large projects will be slow.
- A suite that kills every mutant can still test the wrong thing. testbite says nothing about whether a method is right.

## License

Apache-2.0. See `LICENSE`.

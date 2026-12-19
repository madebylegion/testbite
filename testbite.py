"""testbite: check whether the tests for a Python file can fail.

It makes one small deliberate error at a time in SOURCE_FILE, runs the test
command against each altered copy of the project, and lists the errors the
tests did not catch.
"""
import argparse
import ast
import json
import os
import shutil
import subprocess
import sys
import tempfile

__version__ = "0.1.0"

SWAPS = {
    ast.Lt: ast.LtE, ast.LtE: ast.Lt, ast.Gt: ast.GtE, ast.GtE: ast.Gt,
    ast.Eq: ast.NotEq, ast.NotEq: ast.Eq,
    ast.Add: ast.Sub, ast.Sub: ast.Add, ast.Mult: ast.Div, ast.Div: ast.Mult,
}
FLIP_KEYWORDS = ("axis", "ddof")  # keyword value 0 <-> 1


class Mutator(ast.NodeTransformer):
    """Counts mutation sites; changes only the site whose number is `target`.

    With target=None it only counts, so one class serves both passes.
    """

    def __init__(self, target=None):
        self.target = target
        self.count = 0
        self.info = None  # (line, original, mutant) of the changed site

    def _hit(self, node, new):
        """True when this site is the target; records what changed."""
        self.count += 1
        if self.count - 1 != self.target:
            return False
        self.info = (node.lineno, ast.unparse(node), ast.unparse(new))
        return True

    def _site(self, node, new):
        """Return the replacement for `node` if this is the target site."""
        return new if self._hit(node, new) else node

    def visit_Compare(self, node):
        self.generic_visit(node)
        for i, op in enumerate(node.ops):
            if type(op) in SWAPS:
                new = ast.copy_location(
                    ast.Compare(node.left, list(node.ops), node.comparators), node)
                new.ops[i] = SWAPS[type(op)]()
                if self._hit(node, new):
                    return new
        return node

    def visit_BinOp(self, node):
        self.generic_visit(node)
        if type(node.op) in SWAPS:
            new = ast.copy_location(
                ast.BinOp(node.left, SWAPS[type(node.op)](), node.right), node)
            return self._site(node, new)
        return node

    def visit_keyword(self, node):
        v = node.value
        flip = (node.arg in FLIP_KEYWORDS and isinstance(v, ast.Constant)
                and type(v.value) is int and v.value in (0, 1))
        if not flip:
            return self.generic_visit(node)
        new = ast.keyword(node.arg, ast.Constant(1 - v.value))
        new = ast.copy_location(new, node)
        new.lineno = getattr(node, "lineno", v.lineno)
        # keyword nodes have no unparse form of their own on 3.10, so report
        # the keyword as text by hand.
        self.count += 1
        if self.count - 1 == self.target:
            self.info = (v.lineno, f"{node.arg}={v.value}", f"{node.arg}={1 - v.value}")
            return new
        return node

    def visit_Constant(self, node):
        v = node.value
        if isinstance(v, bool):
            return self._site(node, ast.copy_location(ast.Constant(not v), node))
        if isinstance(v, int):
            for d in (1, -1):
                new = ast.copy_location(ast.Constant(v + d), node)
                if self._hit(node, new):
                    return new
        return node


def count_sites(tree):
    m = Mutator()
    m.visit(ast.parse(ast.unparse(tree)))
    return m.count


def make_mutant(source, n):
    """Return (mutated source text, (line, original, mutant)) for site n."""
    m = Mutator(n)
    tree = m.visit(ast.parse(source))
    ast.fix_missing_locations(tree)
    return ast.unparse(tree), m.info


def run_tests(cmd, folder, timeout):
    """Return 'killed', 'survived' or 'timeout' for one test run."""
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    try:
        p = subprocess.run(cmd, shell=True, cwd=folder, env=env, timeout=timeout,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except subprocess.TimeoutExpired:
        return "timeout"
    return "survived" if p.returncode == 0 else "killed"


def mutate(source_file, test_cmd, timeout=60):
    """Run every mutant; return a list of result dicts. Raises on a bad baseline."""
    project = os.getcwd()
    rel = os.path.relpath(os.path.abspath(source_file), project)
    if rel.startswith(".."):
        raise SystemExit("SOURCE_FILE must be inside the current folder")
    with open(source_file, encoding="utf-8") as f:
        source = f.read()
    # ponytail: sequential runs, one full project copy per mutant. Upgrade
    # path: parallel workers and test selection.
    skip = shutil.ignore_patterns(".git", "__pycache__")
    results = []
    with tempfile.TemporaryDirectory() as tmp:
        base = os.path.join(tmp, "base")
        shutil.copytree(project, base, ignore=skip)
        if run_tests(test_cmd, base, timeout) != "survived":
            raise SystemExit("tests fail on the unchanged code; fix them first")
        for n in range(count_sites(ast.parse(source))):
            text, (line, orig, mut) = make_mutant(source, n)
            work = os.path.join(tmp, f"m{n}")
            shutil.copytree(project, work, ignore=skip)
            with open(os.path.join(work, rel), "w", encoding="utf-8") as f:
                f.write(text)
            res = run_tests(test_cmd, work, timeout)
            shutil.rmtree(work)
            results.append({"line": line, "original": orig, "mutant": mut,
                            "result": res})
    return results


def report(results):
    rows = ["| line | original | mutant | result |", "|---:|---|---|---|"]
    for r in results:
        esc = lambda s: s.replace("|", "\\|")
        rows.append(f"| {r['line']} | `{esc(r['original'])}` | `{esc(r['mutant'])}` "
                    f"| {r['result']} |")
    survived = sum(r["result"] == "survived" for r in results)
    rows.append("")
    rows.append(f"{len(results)} mutants, {len(results) - survived} killed, "
                f"{survived} survived")
    return "\n".join(rows), survived


def main(argv=None):
    ap = argparse.ArgumentParser(prog="testbite", description=__doc__)
    ap.add_argument("source_file", metavar="SOURCE_FILE")
    ap.add_argument("--test-cmd", required=True, help="command that runs the tests")
    ap.add_argument("--json", metavar="FILE", help="also write the results as JSON")
    ap.add_argument("--timeout", type=int, default=60, help="seconds per mutant")
    a = ap.parse_args(argv)
    results = mutate(a.source_file, a.test_cmd, a.timeout)
    text, survived = report(results)
    print(text)
    if a.json:
        with open(a.json, "w", encoding="utf-8") as f:
            json.dump(results, f, indent=2)
    return 1 if survived else 0


if __name__ == "__main__":
    sys.exit(main())

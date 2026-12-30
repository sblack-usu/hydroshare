#!/bin/sh
# Run from any directory. A fresh output tree prevents stale endpoints surviving regeneration.
set -eu
cd "$(dirname "$0")"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
uv run --no-project --python 3.12 --with openapi-python-client==0.27.1 --with ruff==0.17.8 \
  openapi-python-client generate --path openapi.json --config generator.yaml \
  --meta setup --output-path "$tmp/package" --fail-on-warning
mkdir -p generated
cp "$tmp/package/setup.py" "$tmp/package/pyproject.toml" generated/
# Replace only the generated package, keeping documentation and the notebook separate.
if test -d generated/hydroshare_client; then
    mv generated/hydroshare_client "$tmp/previous"
fi
mv "$tmp/package/hydroshare_client" generated/
# Wrap long generated docstring lines to the repository's 120-column limit.
python3 - <<'PY'
import ast
from pathlib import Path
import textwrap

for file in Path("generated/hydroshare_client").rglob("*.py"):
    source = file.read_text()
    lines = source.splitlines(keepends=True)
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant) and isinstance(node.value.value, str):
            for i in range(node.lineno - 1, node.end_lineno):
                line = lines[i].rstrip()
                if len(line) > 120:
                    indent = " " * (len(line) - len(line.lstrip()))
                    lines[i] = textwrap.fill(line.lstrip(), width=120, initial_indent=indent,
                                             subsequent_indent=indent+"    ", break_on_hyphens=False) + "\n"
    result = "".join(lines)
    def code(text):
        tree = ast.parse(text)
        for node in ast.walk(tree):
            if isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant) and isinstance(node.value.value, str):
                node.value.value = ""
        return ast.dump(tree)
    assert code(source) == code(result)
    if source != result:
        file.write_text(result)
PY

"""Every text of the interface has a translation, with the same placeholders, and none is left over."""
import ast
import glob
import json
import os
import re

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../package/usr/")
texts = set()
for path in glob.glob(ROOT + "bin/*") + glob.glob(ROOT + "lib/macmint-desktop/*.py"):
    for node in ast.walk(ast.parse(open(path, encoding="utf-8").read())):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "_":
            texts.add(node.args[0].value)
for path in glob.glob(ROOT + "share/cinnamon/applets/*/*.js"):
    source = open(path, encoding="utf-8").read()
    texts |= {t.replace("\\'", "'") for t in re.findall(r"\btr\('((?:[^'\\]|\\.)*)'", source)}
assert len(texts) > 60, len(texts)
for path in glob.glob(ROOT + "share/macmint-desktop/locale/*.json"):
    catalog = json.load(open(path, encoding="utf-8"))
    name = os.path.basename(path)
    assert not texts - set(catalog), (name, "missing", texts - set(catalog))
    assert not set(catalog) - texts, (name, "unused", set(catalog) - texts)
    for text, translation in catalog.items():
        assert text.count("%s") == translation.count("%s") and translation.strip(), (name, text)
print("ok", len(texts), "texts")
# "_" must stay the translation function: no function may both assign it and call it
for path in glob.glob(ROOT + "bin/*") + glob.glob(ROOT + "lib/macmint-desktop/*.py"):
    for function in ast.walk(ast.parse(open(path, encoding="utf-8").read())):
        if isinstance(function, ast.FunctionDef):
            names = [n for n in ast.walk(function) if isinstance(n, ast.Name) and n.id == "_"]
            assert not (any(isinstance(n.ctx, ast.Store) for n in names) and
                        any(isinstance(n, ast.Call) and getattr(n.func, "id", "") == "_" for n in ast.walk(function))), (path, function.name)

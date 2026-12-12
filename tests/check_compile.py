import pathlib

files = list(pathlib.Path(".").rglob("*.py"))
for path in files:
    compile(path.read_text(encoding="utf-8"), str(path), "exec")
print(f"OK {len(files)} ta Python fayl kompilyatsiya testidan o'tdi")

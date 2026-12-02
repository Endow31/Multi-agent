from pathlib import Path
parts = [Path("README.md").read_text(encoding="utf-8"), Path("_readme_p3.md").read_text(encoding="utf-8"), Path("_readme_p4.md").read_text(encoding="utf-8")]
parts = [p.replace(chr(13) + chr(10), chr(10)).replace(chr(13), chr(10)) for p in parts]
Path("README.md").write_text((chr(10) * 2).join(parts), encoding="utf-8")
print("combined", [len(p) for p in parts])

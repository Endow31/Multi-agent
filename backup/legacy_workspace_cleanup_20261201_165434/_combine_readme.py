from pathlib import Path
parts=[Path("README.md").read_text(encoding="utf-8"),Path("_readme_p3.md").read_text(encoding="utf-8"),Path("_readme_p4.md").read_text(encoding="utf-8")]
Path("README.md").write_text("`n".join(parts).replace("`r`n","`n"),encoding="utf-8",newline="`n")
print("combined", [len(p) for p in parts])

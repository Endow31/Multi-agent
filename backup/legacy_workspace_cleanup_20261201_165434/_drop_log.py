from pathlib import Path
p = Path("backup/v6.0_final_20261201_082059/_backup_qa.log")
if p.is_file():
    p.unlink()
print("exists", p.exists())

from pathlib import Path
import shutil
for rel in ['report/TRO_report.md', 'report/TRO_report.html', 'report/TRO_report.docx']:
    src = Path(rel)
    dst = Path('backup/v6.2_final_20261202_044928') / rel
    shutil.copy2(src, dst)
    print('updated', rel)
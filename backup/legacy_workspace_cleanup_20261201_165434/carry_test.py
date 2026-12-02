import sys
from pathlib import Path
mode=sys.argv[1]
src=Path('report/_v5sections/sec7_ascii.txt')
exp=Path(sys.argv[2]) if len(sys.argv)>2 else None
print('carry mode',mode,'exists',src.exists())
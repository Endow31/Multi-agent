import json, os
from collections import Counter
d=json.load(open('backup/legacy_v62_cleanup_20261202_022625/ARCHIVE_MANIFEST.json',encoding='utf-8'))
print('count',d['count'])
print(Counter(os.path.dirname(f['path']) for f in d['files']))

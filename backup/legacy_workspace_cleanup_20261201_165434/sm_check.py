import json,numpy as np
d=json.load(open('sim/results/e56_v5_summary.json',encoding='utf-8')) if __import__('os').path.exists('sim/results/e56_v5_summary.json') else None
print('exists' if d else 'no summary yet')

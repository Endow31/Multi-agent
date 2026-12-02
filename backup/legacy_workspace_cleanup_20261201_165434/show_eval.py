import io
s=io.open('sim/metrics_v5.py',encoding='utf-8').read()
i=s.index('def evaluate(')
print(s[i:i+2200])

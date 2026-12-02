import io
p='sim/exp_v5_closed_loop.py'
s=io.open(p,encoding='utf-8').read()
# replace run() fixed initialisation with best pose at dx=0 L=20? currently uses P0 L=20. show snippet
print(s[s.index('def run('):s.index('def run(')+1800])

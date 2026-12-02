import hashlib, os, json
bk='backup/v6.1_pre_v62_20261201_182728'
frozen=['sim/flap_v6.py','sim/scene_v6.py','sim/metrics_v5.py']
for f in frozen:
    a=hashlib.sha256(open(f,'rb').read()).hexdigest()
    cands=[os.path.join(bk,f), os.path.join(bk,'workspace',f)]
    hit=None
    for c in cands:
        if os.path.exists(c):
            hit=(c,hashlib.sha256(open(c,'rb').read()).hexdigest())
            break
    print(f, a, 'backup', hit[1] if hit else 'NOT FOUND', 'SAME' if hit and hit[1]==a else 'DIFF')
print()
for f in sorted(os.listdir(bk))[:10]: print('bk entry',f)

import os, json
root='.'
for d in ['sim','sim/results','figures','report','tools','backup/v4.0_20261130_124531']:
 print(d, sum(len(fs) for _,_,fs in os.walk(d)), 'files', sum(os.path.getsize(os.path.join(dp,f)) for dp,_,fs in os.walk(d) for f in fs)//1024//1024, 'MB')

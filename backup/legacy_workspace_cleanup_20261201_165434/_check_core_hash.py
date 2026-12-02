import hashlib

base = "backup/v6.0_pre_v61_20261201_101251/"
for name in ("sim/scene_v6.py", "sim/flap_v6.py", "sim/metrics_v5.py"):
    a = open(base + name, "rb").read()
    b = open(name, "rb").read()
    print(name, "identical:", hashlib.sha256(a).hexdigest() == hashlib.sha256(b).hexdigest(),
          hashlib.sha256(b).hexdigest()[:16])

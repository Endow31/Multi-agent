from pathlib import Path
p = Path("report/_v6sections/sec8.md")
t = p.read_text(encoding="utf-8")
old = "κ=1 的弱筋膜耦合床面法向保持 $n_z\\ge0.968$，入射角不是首个绑定门；失败首先来自 β（86/159）与暴露（56/159），0° 镜还卡在居中/hard_V/覆盖（§7.10）；"
new = "κ=1 的弱筋膜耦合床面法向保持 $n_z\\ge0.968$；`e66` 显示首个失败门是暴露（64/140）与居中（38–52/140），不是杆-片净空或视线-杆净空（§7.9）；"
if old not in t:
    raise SystemExit("old not found")
p.write_text(t.replace(old, new), encoding="utf-8", newline="\n")
print("patched sec8")

import io
p="report/_v6sections/sec7.md"
s=io.open(p,encoding="utf-8").read()
old="`e66` 对每个“κ/镜型”的 240 个无姿态状态记录首个失败门"
new="`e66` 对每个“κ/镜型”的 140 个无姿态状态记录首个失败门"
print(old in s)
s=s.replace(old,new)
io.open(p,"w",encoding="utf-8",newline="\n").write(s)

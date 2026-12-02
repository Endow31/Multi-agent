import io
src = io.open("report/_v5sections/sec2.md", encoding="utf-8").read()
# Only version token and the stale quantitative row need replacement; retain the audit narrative.
src = src.replace("v5.1 中 κ=0 的 B0 70%、B1 45%，而 B2/B3/C 都能到 100%；κ=1 的 C 90% vs B3 15%（§7.9）",
                  "v6 中 κ=0 的 B0 65%、B2 0%、B3 40%、C 100%；κ=1 的 B0 10%、B2 0%、B3 0%、C 75%（§7.7）")
io.open("report/_v6sections/sec2.md","w",encoding="utf-8",newline="\n").write(src)
print("sec2", len(src))

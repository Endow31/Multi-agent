import io
p = r"sim\make_fig_v6_panels.py"
s = io.open(p, encoding="utf-8").read()
old_cases = '''cases = [
    ("U_mid", 30.0, 1.0, 80.0, 16.0, True, "成功：U_mid, 30°, κ=1"),
    ("U_right", 30.0, 1.0, 80.0, 16.0, None, "成功：U_right, 30°, κ=1"),
    ("U_left", 30.0, 1.0, 80.0, 16.0, False, "失败：U_left, 30°, κ=1"),
    ("L_low", 30.0, 1.0, 80.0, 16.0, False, "失败：L_low, 30°, κ=1"),
]'''
new_cases = '''cases = [
    ("U_mid", 30.0, 1.0, 80.0, 16.0, True, "成功 · U_mid · 30° · κ=1"),
    ("U_right", 30.0, 1.0, 80.0, 16.0, None, "成功 · U_right · 30° · κ=1"),
    ("U_left", 30.0, 1.0, 80.0, 16.0, False, "失败 · U_left · 30° · κ=1"),
    ("L_low", 30.0, 1.0, 80.0, 16.0, False, "失败 · L_low · 30° · κ=1"),
]'''
assert old_cases in s
s = s.replace(old_cases, new_cases)
s = s.replace('status = "V=%.2f, θ=%.1f°, β=%.1f°" % (row["V"], row["theta"], row["beta"])',
              'status = "V=%.2f  |  θ=%.1f°  |  β=%.1f°" % (row["V"], row["theta"], row["beta"])')
s = s.replace('ax.set_title(title + "\\n" + status, fontproperties=F.FONT_B, fontsize=8.4, color=col, pad=3)',
              'ax.set_title(title, fontproperties=F.FONT_B, fontsize=9.2, color=col, pad=3)\n    ax.text(0.02, 0.98, status, transform=ax.transAxes, ha="left", va="top",\n            fontsize=7.6, fontproperties=F.FONT_B, color=col,\n            bbox=dict(boxstyle="round,pad=0.22", fc="white", ec="none", alpha=0.86))')
io.open(p,"w",encoding="utf-8",newline="\n").write(s)
print("ok")

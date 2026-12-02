"""重生成 report/TRO_report.html 与 report/TRO_report.docx。

用法（仓库根目录）：
    python tools/build_report.py
"""
import os, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def run(script):
    print(">>", script, flush=True)
    r = subprocess.run([sys.executable, os.path.join(ROOT, "tools", script)], cwd=ROOT)
    if r.returncode != 0:
        raise SystemExit("failed: " + script)

if __name__ == "__main__":
    run("_build_html.py")
    run("_build_docx.py")
    print("done: report/TRO_report.html, report/TRO_report.docx")

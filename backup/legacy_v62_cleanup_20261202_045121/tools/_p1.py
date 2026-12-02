from pathlib import Path
p = Path('report/_v62sections/sec7.md')
s = p.read_text(encoding='utf-8')
s = s.replace('**在失域内 roll 很大**：ψ=115° 时 roll=−67.87°、ψ=120° 时 −165.7°、ψ=140° 时 −174.7°。',
              '**在失域内 roll 很大**：ψ=115° 时 roll=−67.87°、ψ=120° 时 −165.7°、ψ=140° 时 −174.7°；图 32(a) 的滚转曲线显示这一区间（−40° 量级的拐点出现在 115° 前后）。')
p.write_text(s, encoding='utf-8')
print('ok')
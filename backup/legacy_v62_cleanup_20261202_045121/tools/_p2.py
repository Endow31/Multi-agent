from pathlib import Path
p = Path('report/_v62sections/sec5.md')
s = p.read_text(encoding='utf-8')
s = s.replace('v6.2 报告了三条负结果（roll 未激活、3D 侧向开窗不降力、固定镜在上腹端口已够用）',
              'v6.2 报告了四条负结果（roll 在可行域内未激活、3D 侧向开窗不降力、固定镜在上腹端口已够用、慢层只在零梯度陷阱中提供明确救援）')
p.write_text(s, encoding='utf-8')
print('ok')
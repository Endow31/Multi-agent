from pathlib import Path
p=Path('sim/scene_v5.py'); s=p.read_text(encoding='utf-8')
s=s.replace('''def mesh(L):
    L = float(L)
    if L < LS[0] - 1e-9 or L > LS[-1] + 1e-9:
        raise ValueError("L=%.1f outside cached range [%.1f, %.1f]" % (L, LS[0], LS[-1]))
    i = int(np.clip(np.searchsorted(LS, L) - 1, 0, len(LS) - 2))
    a = (LS[i + 1] - L) / (LS[i + 1] - LS[i])
    return a * PS[i] + (1 - a) * PS[i + 1]''','''def mesh(L):
    """Pulled sheet at retraction L (v4 mechanics, monotone translation)."""
    import flap_v5
    return flap_v5.flap(L)''')
p.write_text(s,encoding='utf-8')
print('mesh routed to flap_v5')

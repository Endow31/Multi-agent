import io
p='sim/exp_v5_closed_loop.py'
s=io.open(p,encoding='utf-8').read()
s=s.replace('''        tacc["verify"] += time.perf_counter() - t0
        tacc["n"] += 1
        rows.append(dict(k=k, dx=float(dx), x=[float(v) for v in x],''','''        tacc["verify"] += time.perf_counter() - t0
        tacc["n"] += 1
        x_used = fixed if mode in ("B0", "B1", "B2") else x
        rows.append(dict(k=k, dx=float(dx), x=[float(v) for v in x_used],''')
s=s.replace('''                         L=float(x[4]), roll=float(x[3]),
                         clearance=None if e is None else float(e["clearance"])))''','''                         L=float(x_used[4]), roll=float(x_used[3]),
                         clearance=None if e is None else float(e["clearance"])))''')
s=s.replace('''            print("  %s step %2d V=%s L=%.1f (%.1fs)" %
                  (mode, k, "NA" if e is None else "%.2f" % e["V"], x[4], time.time() - t0), flush=True)''','''            print("  %s step %2d V=%s L=%.1f (%.1fs)" %
                  (mode, k, "NA" if e is None else "%.2f" % e["V"], x_used[4], time.time() - t0), flush=True)''')
s=s.replace('''                   dx_end=-36.0, nsteps=20, results=out, wall_sec=float(time.time()-t0)),''','''                   dx_end=DX_END, nsteps=20, results=out, wall_sec=float(time.time()-t0)),''')
s=s.replace('''def run(mode, nsteps=20, dx_end=-36.0):''','''DX_END = -24.0


def run(mode, nsteps=20, dx_end=None):''')
s=s.replace('''    port = np.array(s5.PORTS[PORT_NAME][0], float)
    u0 = s5.access_dir(PORT_NAME)
    az0 = s5.PORTS[PORT_NAME][2]''','''    dx_end = DX_END if dx_end is None else float(dx_end)
    port = np.array(s5.PORTS[PORT_NAME][0], float)
    u0 = s5.access_dir(PORT_NAME)
    az0 = s5.PORTS[PORT_NAME][2]''')
io.open(p,'w',encoding='utf-8').write(s)
print('record actual x, dx_end=-24')

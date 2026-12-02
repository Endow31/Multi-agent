import io
p = r"sim/scene_v5.py"
s = io.open(p, encoding="utf-8").read()

old_init = '''        self.di = di; self.dj = dj; self.n = n
        # local material coordinates of the ROI rest point
        self.e1 = unit(di); self.e2 = unit(dj - (dj @ self.e1) * self.e1)
        self.c0 = Q[i, j]

    def apply(self, x):
        Q, i, j = self.Q, self.i, self.j
        # material mapping: increment along local axes follows the local edges
        dloc = np.asarray(x, float) - self.c0
        a = float(dloc @ self.e1); b = float(dloc @ self.e2)
        S = Q[i, j] + a * unit(self.di) * (np.linalg.norm(self.di) /
                                           max(np.linalg.norm(self.di), 1e-9)) + b * unit(self.dj)
        S = Q[i, j] + a * self.di + b * self.dj
        return S, self.n'''
new_init = '''        self.di = di; self.dj = dj; self.n = n
        self.e1 = unit(di)
        self.e2 = unit(dj - (dj @ self.e1) * self.e1)
        self.rest = _rest_point(i, j)

    def apply(self, x):
        """Map a rest-space point through the deformed material frame.

        S(x) = x_deformed_origin + (a/a0)*di + (b/b0)*dj  with (a,b) the
        rest-space coordinates along the local edges and (a0,b0) the rest edge
        lengths.  At zero deformation S(x)=x, so the spring fixed point is the
        identity -- this is what the first draft got wrong.
        """
        dloc = np.asarray(x, float) - self.rest
        a = float(dloc @ self.e1); b = float(dloc @ self.e2)
        a0 = max(self.a0, 1e-6); b0 = max(self.b0, 1e-6)
        return self.Q[self.i, self.j] + (a / a0) * self.di + (b / b0) * self.dj, self.n'''
assert old_init in s
s = s.replace(old_init, new_init, 1)

# store rest edge lengths
old_edge = '''        di = Q[min(i + 2, NX - 1), j] - Q[max(i - 2, 0), j]
        dj = Q[i, min(j + 2, NY - 1)] - Q[i, max(j - 2, 0)]'''
new_edge = '''        di = Q[min(i + 2, NX - 1), j] - Q[max(i - 2, 0), j]
        dj = Q[i, min(j + 2, NY - 1)] - Q[i, max(j - 2, 0)]
        self.a0 = float(np.linalg.norm(_rest_point(min(i + 2, NX - 1), j)
                                       - _rest_point(max(i - 2, 0), j)))
        self.b0 = float(np.linalg.norm(_rest_point(i, min(j + 2, NY - 1))
                                       - _rest_point(i, max(j - 2, 0))))'''
assert old_edge in s
s = s.replace(old_edge, new_edge, 1)

# add rest-point helper
old_gl = '''def unit(v):'''
new_gl = '''def _rest_point(i, j):
    x = i * LX / (NX - 1)
    y = -HY + j * 2 * HY / (NY - 1)
    z = ZFLOOR + (-ZFLOOR) * (1.0 - x / LX) ** 2
    return np.array([x, y, z], float)


def unit(v):'''
assert old_gl in s
s = s.replace(old_gl, new_gl, 1)
io.open(p, "w", encoding="utf-8", newline="\n").write(s)
print("material_frame fixed")

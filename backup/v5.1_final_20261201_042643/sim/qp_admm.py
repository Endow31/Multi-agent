"""Dense ADMM QP solver (OSQP-style), pure numpy.

    minimize    0.5 z'Pz + q'z
    subject to  l <= Az <= u

Written from scratch because the target interpreter (Python 3.15) has no OSQP
wheel. Sizes used here are tiny (n <= 6, m <= 12), so a dense Cholesky factor is
cached across iterations and one solve costs tens of microseconds.

Added over a textbook ADMM: residual balancing (rho adaptation) and a
stagnation stop, so the solver returns instead of grinding to max_iter.
"""
import numpy as np
from scipy.linalg import cho_factor, cho_solve


class ADMMQP:
    def __init__(self, P, q, A, l, u, sigma=1.0, rho=1e-6, max_iter=600,
                 eps_abs=1e-6, eps_rel=1e-6, adapt=False, stall=10**9):
        self.P = np.asarray(P, float)
        self.q = np.asarray(q, float).ravel()
        self.A = np.asarray(A, float)
        self.l = np.asarray(l, float).ravel()
        self.u = np.asarray(u, float).ravel()
        self.n, self.m = self.P.shape[0], self.A.shape[0]
        self.sigma, self.rho = sigma, rho
        self.max_iter, self.eps_abs, self.eps_rel = max_iter, eps_abs, eps_rel
        self.adapt, self.stall = adapt, stall
        self._refactor()
        self.iters = 0
        self.residual = (np.inf, np.inf)

    def _refactor(self):
        AtA = self.A.T @ self.A
        self._chol = cho_factor(self.P + self.sigma * AtA + self.rho * np.eye(self.n), lower=True)

    def solve(self, z0=None):
        n, m = self.n, self.m
        x = np.zeros(n) if z0 is None else np.array(z0, float)
        Ax = self.A @ x
        z = np.clip(Ax, self.l, self.u)
        y = np.zeros(m)
        At = self.A.T
        best, stall = np.inf, 0
        for k in range(self.max_iter):
            rhs = self.sigma * (At @ z) - self.q - At @ y
            x = cho_solve(self._chol, rhs)
            Ax = self.A @ x
            z_new = np.clip(Ax + y / self.sigma, self.l, self.u)
            y = y + self.sigma * (Ax - z_new)
            z = z_new

            r_prim = float(np.linalg.norm(Ax - z))
            r_dual = float(np.linalg.norm(self.P @ x + self.q + At @ y))
            sc_p = max(float(np.linalg.norm(Ax)), float(np.linalg.norm(z)), 1e-12)
            sc_d = max(float(np.linalg.norm(At @ y)), float(np.linalg.norm(self.P @ x)), 1e-12)
            if r_prim <= self.eps_abs + self.eps_rel * sc_p and r_dual <= self.eps_abs + self.eps_rel * sc_d:
                self.iters = k + 1
                self.residual = (r_prim, r_dual)
                return x

            # residual balancing: keep the two residuals within 10x of each other
            if self.adapt and k % 10 == 9:
                ratio = r_prim / max(r_dual, 1e-14)
                if ratio > 10:
                    self.sigma *= 1.6; self._refactor()
                elif ratio < 0.1:
                    self.sigma /= 1.6; self._refactor()

            # stagnation: objective stopped moving (ADMM tail is linear, not quadratic)
            obj = 0.5 * x @ self.P @ x + self.q @ x
            if obj < best - 1e-12:
                best, stall = obj, 0
            else:
                stall += 1
                if stall >= self.stall and r_prim < 1e-3 * max(sc_p, 1.0):
                    self.iters = k + 1
                    self.residual = (r_prim, r_dual)
                    return x
        self.iters = self.max_iter
        self.residual = (r_prim, r_dual)
        return x


def solve_qp(P, q, A, l, u, **kw):
    return ADMMQP(P, q, A, l, u, **kw).solve()


# ---------------------------------------------------------------- self-test
def _selftest(n_trials=40, verbose=True):
    from scipy.optimize import minimize
    rng = np.random.default_rng(0)
    worst_obj = worst_viol = 0.0
    iters = []
    for _ in range(n_trials):
        n = int(rng.integers(3, 9))
        M = rng.normal(size=(n, n))
        P = M @ M.T + 0.05 * np.eye(n)
        q = rng.normal(size=n)
        m = int(rng.integers(n, 3 * n))
        A = rng.normal(size=(m, n))
        z_ref = rng.normal(size=n)
        sl = rng.uniform(0.1, 1.0, size=m)
        Az = A @ z_ref
        l = Az - sl - rng.uniform(0, 1, size=m)
        u = Az + sl + rng.uniform(0, 1, size=m)

        s = ADMMQP(P, q, A, l, u, max_iter=6000)
        z = s.solve()
        iters.append(s.iters)

        cons = [{"type": "ineq", "fun": (lambda zz, i=i: (A @ zz)[i] - l[i])} for i in range(m)]
        cons += [{"type": "ineq", "fun": (lambda zz, i=i: u[i] - (A @ zz)[i])} for i in range(m)]
        r = minimize(lambda zz: 0.5 * zz @ P @ zz + q @ zz, np.zeros(n),
                     constraints=cons, method="SLSQP",
                     options={"ftol": 1e-14, "maxiter": 1000})
        worst_obj = max(worst_obj, abs(0.5 * z @ P @ z + q @ z - (0.5 * r.x @ P @ r.x + q @ r.x)))
        worst_viol = max(worst_viol, float(max(np.max(A @ z - u), np.max(l - A @ z), 0.0)))
    if verbose:
        print("ADMM vs SLSQP over %d QPs: max |obj diff| = %.2e, max violation = %.2e, "
              "median iters = %d" % (n_trials, worst_obj, worst_viol, int(np.median(iters))))
    return worst_obj, worst_viol


if __name__ == "__main__":
    _selftest()

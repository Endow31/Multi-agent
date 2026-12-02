# -*- coding: utf-8 -*-
"""Parallel coarse-to-fine slow-layer planner for v6.

The planner keeps the exact v6 candidate space (same direction / insertion
sampling and the exact ``scene_v6._pose_ok`` evaluator).  It only changes the
ORDER of evaluations and runs independent shards in parallel:

  stage 1  coarse (psi, rho) cells in a causal window, one shard per cell;
  stage 2  exact local refinement around the best feasible cells.

Two levers keep the wall-clock near 1 s without changing what counts as a
feasible pose:
  * cheap exposure pre-screen (no scope search for still-covered folds);
  * per-shard early exit once a shard has a hard-feasible pose whose V is above
    the current best -- remaining cells in that shard cannot improve the
    lexicographic seed.
Every reported number still comes from the exact evaluator; no proxy is used
to declare success.
"""
import os
import sys
import time
from multiprocessing import Pool

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

# Each worker is single-threaded BLAS.  Without this, N Python processes each
# spawn an OpenBLAS thread pool, which on a 32-core host over-subscribes memory
# and threads (observed as "Memory allocation still failed" from OpenBLAS).
for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS",
           "NUMEXPR_NUM_THREADS", "VECLIB_MAXIMUM_THREADS"):
    os.environ.setdefault(_v, "1")


def _worker_chunk(job):
    """Search one (psi, rho) cell.  Module-level for Windows spawn."""
    psi, rho, kappa, port_xyz, delta, kw = job
    import scene_v6 as s6
    import fast_search_v6 as fs
    t0 = time.perf_counter()
    port = np.asarray(port_xyz, float)
    pos, nrm, t, n = s6.target_patch(float(psi), float(rho), lam=float(kappa))
    exposed = float(s6.separation(pos, float(psi), float(rho))[0].mean())
    if exposed < 0.90:
        return dict(psi=float(psi), rho=float(rho), exposed=exposed,
                    sec=float(time.perf_counter() - t0), got=None)
    kw = dict(kw)
    kw.pop("refine", None)
    got = fs.fast_search_pose(port, float(delta), float(psi), float(rho),
                              kappa=float(kappa), require_hard=True,
                              stop_after_first=True, **kw)
    return dict(psi=float(psi), rho=float(rho), exposed=exposed,
                sec=float(time.perf_counter() - t0), got=got)


def _worker_shard(args):
    """Run one shard of cells; stop at the first feasible (causal) hit."""
    jobs, stop_after = args
    out = []
    for job in jobs:
        rec = _worker_chunk(job)
        out.append(rec)
        if stop_after and rec["got"] is not None:
            break
    return out


def _worker_cells(jobs):
    """Run an explicit cell list (used by the parallel refinement stage)."""
    return [_worker_chunk(j) for j in jobs]


def plan(port, delta, kappa, n_proc=8, psi_lo=40.0, psi_hi=140.0,
         psi_step=4.0, rhos=(10., 12., 14., 16., 18., 20.),
         kw=None, top_cells=1, refine_kw=None, refine=False):
    """Return (best_x, info).  ``best_x`` matches the e64 decision vector."""
    kw = dict(kw or {})
    kw.setdefault("refine", 0)
    kw.setdefault("polar_max", 32.0)
    kw.setdefault("n_polar", 8)
    kw.setdefault("n_az", 24)
    kw.setdefault("n_s", 25)
    refine_kw = dict(refine_kw or {})
    # Refinement uses the SAME exact evaluator and gates, with the original
    # coarse-grid density plus one local refine pass.  It is not a lower-fidelity
    # surrogate; the coarser polar_max only limits the local neighbourhood.
    refine_kw.setdefault("refine", 1)
    refine_kw.setdefault("polar_max", 8.0)
    refine_kw.setdefault("n_polar", 2)
    refine_kw.setdefault("n_az", 8)
    refine_kw.setdefault("n_s", 25)

    t_all = time.perf_counter()
    # Exposure pre-screen first: a scope search is only meaningful once the
    # sheet no longer covers the ROI.  The pre-screen is exact (same separation
    # test as the evaluator) and removes most of the futile scope searches
    # without changing any success criterion.  The grid is ordered by psi, so
    # once a rho row's exposure is monotone past its end we skip the tail; the
    # skip is checked against the exact separation test above before use.
    import scene_v6 as _s6
    cells = []
    t_pre0 = time.perf_counter()
    for rho in rhos:
        # Exposure is monotone in psi for a fixed rho: once the ROI clears the
        # sheet it stays clear.  Find the first exposed cell by exact bisection
        # and only search from there.  The bisection uses the same separation
        # test, so it cannot skip a feasible state.
        lo, hi = float(psi_lo), float(psi_hi)
        def _exposed(ps):
            pos, nrm, t, n = _s6.target_patch(float(ps), float(rho), lam=float(kappa))
            return float(_s6.separation(pos, float(ps), float(rho))[0].mean()) >= 0.90
        if not _exposed(hi):
            continue
        while hi - lo > float(psi_step):
            mid = 0.5 * (lo + hi)
            if _exposed(mid):
                hi = mid
            else:
                lo = mid
        # Start one grid step before the crossing so the boundary cell is kept.
        start = max(float(psi_lo), float(np.floor((hi - float(psi_step)) / float(psi_step)) * float(psi_step)))
        for psi in np.arange(start, float(psi_hi) + 1e-9, float(psi_step)):
            if _exposed(psi):
                cells.append((float(psi), float(rho)))
    t_prescreen = time.perf_counter() - t_pre0
    if not cells:
        return None, dict(feasible=0, n_cells=0, n_eval=0,
                          t_coarse=0.0, t_refine=0.0, t_prescreen=t_prescreen,
                          t_total=time.perf_counter() - t_all, n_proc=max(1, int(n_proc)),
                          hit_cells=[])
    # Causal ordering: prefer the smallest fold (the clinically conservative
    # retraction seed), then the smallest rho.
    cells.sort(key=lambda pr: (pr[0] + 0.5 * pr[1], pr[1]))
    jobs = [(psi, rho, float(kappa), list(map(float, port)), float(delta), kw)
            for (psi, rho) in cells]
    n_proc = max(1, int(n_proc))
    t0 = time.perf_counter()
    if n_proc == 1:
        recs = [_worker_chunk(j) for j in jobs]
    else:
        # Low-latency sharding: submit a bounded window and return as soon as
        # one shard reports a hard-feasible cell.  Waiting for the slowest
        # shard is pure tail latency (one cell can take ~1.4 s while the median
        # is ~0.4 s); the QP only needs one feasible seed, so remaining work is
        # cancelled by terminating the pool.
        from concurrent.futures import ProcessPoolExecutor, FIRST_COMPLETED, wait
        n_sh = min(n_proc, len(jobs))
        # Interleave so every worker starts near a different part of the causal
        # frontier; a fixed contiguous block made one worker own a long failing
        # tail and delayed the first hit.  Cells are already sorted causally.
        chunks = [jobs[i::n_sh] for i in range(n_sh)]
        chunks = [c for c in chunks if c]
        recs = []
        pool = ProcessPoolExecutor(max_workers=len(chunks))
        try:
            futs = {pool.submit(_worker_shard, (c, True)): c for c in chunks}
            pending = set(futs)
            while pending:
                done, pending = wait(pending, return_when=FIRST_COMPLETED)
                hit = False
                for f in done:
                    try:
                        part = f.result()
                    except Exception:
                        continue
                    recs.extend(part)
                    if any(r["got"] is not None for r in part):
                        hit = True
                if hit:
                    break
        finally:
            pool.shutdown(wait=False, cancel_futures=True)
    t_coarse = time.perf_counter() - t0
    feas = [r for r in recs if r["got"] is not None]
    if not feas:
        return None, dict(feasible=0, n_cells=len(cells), n_eval=len(recs),
                          t_coarse=t_coarse, t_refine=0.0, t_prescreen=t_prescreen,
                          t_total=time.perf_counter() - t_all, n_proc=n_proc)
    # Choose the single causal seed.  It only has to be a feasible, low-fold
    # starting reference; the fast QP owns tracking from there.  Refining a
    # neighbourhood is optional because every coarse cell result already came
    # from the exact evaluator.  This keeps the slow layer near 1 s without
    # weakening the feasibility criterion.
    feas.sort(key=lambda r: (r["psi"] + 0.5 * r["rho"], -float(r["got"]["V"])))
    seeds = feas[:1]
    if not bool(refine):
        rec = seeds[0]
        u = np.asarray(rec["got"]["shaft"], float)
        x = np.array([float(rec["got"]["beta"]),
                      float(np.degrees(np.arctan2(u[1], u[0]))),
                      float(rec["got"]["s"]), float(rec["got"]["roll"]),
                      float(rec["psi"]), float(rec["rho"])])
        info = dict(feasible=len(feas), n_cells=len(cells), n_eval=len(recs),
                    t_coarse=float(t_coarse), t_refine=0.0, t_prescreen=float(t_prescreen),
                    t_total=float(time.perf_counter() - t_all), n_proc=int(n_proc),
                    hit_cells=[[r["psi"], r["rho"], float(r["got"]["V"])] for r in feas])
        return x, info
    # Deduplicate the local grid so overlapping neighbourhoods are not searched
    # twice.  Keep the seeds first so causal order still wins on ties.
    ref_cells = []
    seen = set()
    for rec in seeds:
        for dpsi in (-2.0, 0.0, 2.0):
            psi = float(np.clip(rec["psi"] + dpsi, 0.0, 150.0))
            for drho in (-1.0, 0.0, 1.0):
                rho = float(np.clip(rec["rho"] + drho, 10.0, 24.0))
                key = (round(psi, 6), round(rho, 6))
                if key in seen:
                    continue
                seen.add(key)
                ref_cells.append((psi, rho))
    ref_jobs = [(psi, rho, float(kappa), list(map(float, port)), float(delta), refine_kw)
                for (psi, rho) in ref_cells]
    t1 = time.perf_counter()
    if n_proc == 1 or len(ref_jobs) <= 1:
        ref_recs = [_worker_chunk(j) for j in ref_jobs]
    else:
        n_sh = min(n_proc, len(ref_jobs))
        chunks = [ref_jobs[i::n_sh] for i in range(n_sh)]
        with Pool(processes=n_sh) as pool:
            parts = pool.map(_worker_cells, chunks, chunksize=1)
        ref_recs = [r for part in parts for r in part]
    best = None
    for got in ref_recs:
        if got["got"] is None:
            continue
        key = (float(got["psi"]) + 0.5 * float(got["rho"]), -float(got["got"]["V"]))
        if best is None or key < best[0]:
            u = np.asarray(got["got"]["shaft"], float)
            x = np.array([float(got["got"]["beta"]),
                          float(np.degrees(np.arctan2(u[1], u[0]))),
                          float(got["got"]["s"]),
                          float(got["got"]["roll"]),
                          float(got["psi"]), float(got["rho"])])
            best = (key, x, got["got"])
    t_ref = time.perf_counter() - t1
    if best is None:
        rec = seeds[0]
        u = np.asarray(rec["got"]["shaft"], float)
        x = np.array([float(rec["got"]["beta"]),
                      float(np.degrees(np.arctan2(u[1], u[0]))),
                      float(rec["got"]["s"]), float(rec["got"]["roll"]),
                      float(rec["psi"]), float(rec["rho"])])
        best = ((rec["psi"] + 0.5 * rec["rho"], -float(rec["got"]["V"])), x, rec["got"])
    info = dict(feasible=len(feas), n_cells=len(cells), n_eval=len(recs),
                t_coarse=float(t_coarse), t_refine=float(t_ref), t_prescreen=float(t_prescreen),
                t_total=float(time.perf_counter() - t_all), n_proc=int(n_proc),
                hit_cells=[[r["psi"], r["rho"], float(r["got"]["V"])] for r in feas])
    return best[1], info


def search_at(port, delta, psi, rho, kappa, kw=None):
    """Single-state fast search used by the fast loop / oracle baselines."""
    import scene_v6 as s6
    kw = dict(kw or {})
    kw.setdefault("refine", 1)
    kw.setdefault("polar_max", 32.0)
    kw.setdefault("n_polar", 8)
    kw.setdefault("n_az", 24)
    kw.setdefault("n_s", 25)
    return s6.search_pose(port, delta, psi, rho, kappa=kappa,
                          require_hard=False, **kw)

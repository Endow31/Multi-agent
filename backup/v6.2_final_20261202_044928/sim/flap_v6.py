# -*- coding: utf-8 -*-
"""V6 flap: arc-length-preserving backward fold about the fixed root.

Geometry
--------
The flap is a developable strip of rest length S=55 mm, fixed along the line
x=0.  It is parameterised by a fold angle psi and a fold radius rho:

    arc part     s in [0, min(S, psi*rho)]:
                 x = rho sin(s/rho),  z = rho (1 - cos(s/rho))
    straight part (if psi*rho < S):
                 continues along the tangent at angle psi from the root

The mapping is arc-length preserving (no stretching), the strip never
self-intersects for psi < 180 deg, and at psi ~ 120-160 deg the free edge has
swept behind the root (x<0) while the bed at x~38 is fully uncovered.  This is
the "fold the gallbladder flap backwards over the liver" morphology, not a
vertical curtain lift.

The strip is invariant along y.  That makes occlusion and bed clearance exact
2-D problems in the x-z plane, which is both faster and free of the height-field
artefact that a folded sheet (multi-valued z over x) would create.
"""
import numpy as np

S_SHEET = 55.0
HY = 28.0


def rest_z(x):
    x = np.asarray(x, float)
    return -0.6 + 0.6 * (1.0 - x / S_SHEET) ** 2


def rest_curve(n=241):
    x = np.linspace(0.0, S_SHEET, n)
    return x, rest_z(x)


def _rest_arclength(n=2001):
    x = np.linspace(0.0, S_SHEET, n)
    z = rest_z(x)
    ds = np.hypot(np.diff(x), np.diff(z))
    s = np.concatenate([[0.0], np.cumsum(ds)])
    return x, s


_RX, _RS = _rest_arclength()


def rest_arclength(x):
    return float(np.interp(float(x), _RX, _RS))


def _arc_len(psi_deg, rho):
    psi = np.deg2rad(float(psi_deg))
    rho = max(float(rho), 1e-3)
    return min(S_SHEET, psi * rho), psi, rho


def curve(psi_deg, rho, n=241):
    """Polyline (x, z) of the folded strip, plus the arc/straight split."""
    key = (round(float(psi_deg), 6), round(float(rho), 6), int(n))
    hit = _CURVE_CACHE.get(key)
    if hit is None:
        s_arc, psi, rho = _arc_len(psi_deg, rho)
        s = np.linspace(0.0, S_SHEET, n)
        a = np.clip(s / rho, 0.0, psi)
        x = rho * np.sin(a)
        z = rho * (1.0 - np.cos(a))
        if s_arc < S_SHEET - 1e-9:
            m = s > s_arc
            d = s[m] - s_arc
            x[m] = rho * np.sin(psi) + d * np.cos(psi)
            z[m] = rho * (1.0 - np.cos(psi)) + d * np.sin(psi)
        else:
            psi = s_arc / rho
        hit = (x, z, float(s_arc), float(psi), float(rho))
        if len(_CURVE_CACHE) > 8192:
            _CURVE_CACHE.clear()
        _CURVE_CACHE[key] = hit
    return hit[0], hit[1], hit[2], hit[3], hit[4]


_CURVE_CACHE = {}


def tangent(psi_deg, rho, n=241):
    x, z, s_arc, psi, rho = curve(psi_deg, rho, n)
    tx = np.gradient(x); tz = np.gradient(z)
    L = np.hypot(tx, tz)
    return tx / np.maximum(L, 1e-9), tz / np.maximum(L, 1e-9), (x, z)


def point_at(psi_deg, rho, s):
    n = 481
    x, z, s_arc, psi, rho = curve(psi_deg, rho, n)
    ss = np.linspace(0.0, S_SHEET, n)
    return float(np.interp(s, ss, x)), float(np.interp(s, ss, z))


def grasp(psi_deg, rho):
    x, z = point_at(psi_deg, rho, S_SHEET)
    return np.array([x, 0.0, z])


def mesh(psi_deg, rho, nx=17, ny=15):
    """Flap mesh with the same (NX, NY) indexing as v5 (root i=0)."""
    x, z, _, _, _ = curve(psi_deg, rho, nx)
    y = np.linspace(-HY, HY, ny)
    X = np.repeat(x[:, None], ny, axis=1)
    Y = np.repeat(y[None, :], nx, axis=0)
    Z = np.repeat(z[:, None], ny, axis=1)
    return np.stack([X, Y, Z], axis=-1).reshape(nx, ny, 3)

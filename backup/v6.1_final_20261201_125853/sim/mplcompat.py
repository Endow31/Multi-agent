# -*- coding: utf-8 -*-
"""Compatibility shim: ensure mpl_toolkits.mplot3d is importable.

Newer matplotlib builds do not expose matplotlib.mpl_toolkits; 3D axes live
in mpl_toolkits.mplot3d.  Importing this module has no other side effects.
"""
import mpl_toolkits.mplot3d  # noqa: F401
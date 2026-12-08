"""Exact counts."""

from __future__ import annotations

from .layout import Layout


def count_trees(layout: Layout) -> int:
    """Number of spanning trees of the layout (so: number of one-line kolams).

    Kirchhoff's matrix-tree theorem: the determinant of the Laplacian with
    one row and column removed. Computed exactly with Bareiss elimination.
    """
    dots = list(layout.order)
    idx = {d: i for i, d in enumerate(dots)}
    n = len(dots)
    if n == 1:
        return 1
    L = [[0] * n for _ in range(n)]
    for a, b in layout.edges():
        i, j = idx[a], idx[b]
        L[i][i] += 1
        L[j][j] += 1
        L[i][j] -= 1
        L[j][i] -= 1
    M = [row[1:] for row in L[1:]]
    m = n - 1
    sign, prev = 1, 1
    for k in range(m - 1):
        if M[k][k] == 0:
            swap = next((r for r in range(k + 1, m) if M[r][k] != 0), None)
            if swap is None:
                return 0
            M[k], M[swap] = M[swap], M[k]
            sign = -sign
        for i in range(k + 1, m):
            for j in range(k + 1, m):
                M[i][j] = (M[i][j] * M[k][k] - M[i][k] * M[k][j]) // prev
        prev = M[k][k]
    return sign * M[m - 1][m - 1]

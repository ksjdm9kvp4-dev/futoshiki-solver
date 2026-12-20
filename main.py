#!/usr/bin/env python3
"""Futoshiki solver: bitmask domains, queue propagation, MRV search.

Input : T puzzles; each 'N K', N rows of N ints (0 = blank),
        then K lines 'r1 c1 r2 c2' meaning grid[r1][c1] < grid[r2][c2].
Output: for each puzzle, N lines of space-separated values 1..N,
        each value once per row and column, all inequalities satisfied.

Reads /input/<id>.in -> /output/<id>.out when that directory holds
cases, otherwise stdin -> stdout.
"""
import os
import sys

sys.setrecursionlimit(10000)

_layout_cache = {}


def _layout(n):
    """Row/column units and per-cell peers for an N x N board."""
    lay = _layout_cache.get(n)
    if lay is None:
        units = [list(range(r * n, r * n + n)) for r in range(n)]
        units += [[r * n + c for r in range(n)] for c in range(n)]
        peers = []
        for i in range(n * n):
            r, c = divmod(i, n)
            peers.append(tuple(j for j in units[r] + units[n + c] if j != i))
        lay = (units, peers, (1 << n) - 1)
        _layout_cache[n] = lay
    return lay


def _propagate(dom, n, ctx, seed):
    """Prune domains in place to a fixpoint; False on contradiction.

    Only cells whose domain changed are reprocessed (work queue):
    a singleton removes its value from row/column peers, and an
    inequality a < b floors b above min(a) and caps a below max(b).
    Rows/columns touched by a change are then scanned for hidden
    singles with bit tricks (values occurring in exactly one cell).
    """
    units, peers, succ, pred, full = ctx
    inq = bytearray(n * n)
    stack = []
    dirty = bytearray(2 * n)
    dirty_list = []
    for i in seed:
        if not inq[i]:
            inq[i] = 1
            stack.append(i)
        r, c = divmod(i, n)
        if not dirty[r]:
            dirty[r] = 1
            dirty_list.append(r)
        if not dirty[n + c]:
            dirty[n + c] = 1
            dirty_list.append(n + c)
    while True:
        while stack:
            i = stack.pop()
            inq[i] = 0
            d = dom[i]
            if not d:
                return False
            if d & (d - 1) == 0:
                for p in peers[i]:
                    dp = dom[p]
                    if dp & d:
                        if dp == d:
                            return False
                        nd = dp & ~d
                        if not nd:
                            return False
                        dom[p] = nd
                        r, c = divmod(p, n)
                        if not dirty[r]:
                            dirty[r] = 1
                            dirty_list.append(r)
                        if not dirty[n + c]:
                            dirty[n + c] = 1
                            dirty_list.append(n + c)
                        if not inq[p]:
                            inq[p] = 1
                            stack.append(p)
            floor_mask = ~((1 << (d & -d).bit_length()) - 1)
            for b in succ[i]:
                db = dom[b]
                nb = db & floor_mask
                if nb != db:
                    if not nb:
                        return False
                    dom[b] = nb
                    r, c = divmod(b, n)
                    if not dirty[r]:
                        dirty[r] = 1
                        dirty_list.append(r)
                    if not dirty[n + c]:
                        dirty[n + c] = 1
                        dirty_list.append(n + c)
                    if not inq[b]:
                        inq[b] = 1
                        stack.append(b)
            cap_mask = (1 << (d.bit_length() - 1)) - 1
            for a in pred[i]:
                da = dom[a]
                na = da & cap_mask
                if na != da:
                    if not na:
                        return False
                    dom[a] = na
                    r, c = divmod(a, n)
                    if not dirty[r]:
                        dirty[r] = 1
                        dirty_list.append(r)
                    if not dirty[n + c]:
                        dirty[n + c] = 1
                        dirty_list.append(n + c)
                    if not inq[a]:
                        inq[a] = 1
                        stack.append(a)
        if not dirty_list:
            return True
        scan, dirty_list = dirty_list, []
        for ui in scan:
            dirty[ui] = 0
        for ui in scan:
            unit = units[ui]
            once = 0
            twice = 0
            for i in unit:
                d = dom[i]
                twice |= once & d
                once |= d
            if once != full:
                return False
            singles = once & ~twice
            while singles:
                bit = singles & -singles
                singles ^= bit
                for i in unit:
                    if dom[i] & bit:
                        if dom[i] != bit:
                            dom[i] = bit
                            r, c = divmod(i, n)
                            if not dirty[r]:
                                dirty[r] = 1
                                dirty_list.append(r)
                            if not dirty[n + c]:
                                dirty[n + c] = 1
                                dirty_list.append(n + c)
                            if not inq[i]:
                                inq[i] = 1
                                stack.append(i)
                        break
        if not stack and not dirty_list:
            return True


def _search(dom, n, ctx, degree):
    # MRV branch, ties broken by inequality degree.
    best = -1
    best_count = n + 1
    best_dom = 0
    best_deg = -1
    for i, d in enumerate(dom):
        c = d.bit_count()
        if 1 < c and (c < best_count or (c == best_count and degree[i] > best_deg)):
            best = i
            best_count = c
            best_dom = d
            best_deg = degree[i]
    if best < 0:
        return dom
    d = best_dom
    while d:
        bit = d & -d
        d ^= bit
        nd = dom[:]
        nd[best] = bit
        if _propagate(nd, n, ctx, (best,)):
            solved = _search(nd, n, ctx, degree)
            if solved is not None:
                return solved
    return None


def _initial_domains(n, grid, pairs):
    """Domains filtered by inequality-chain bounds and the givens.

    A cell with a chain of L cells forced below it is at least L+1;
    a chain of U cells forced above it caps it at N-U.
    """
    m = n * n
    below = [0] * m
    above = [0] * m
    for _ in range(m):
        moved = False
        for a, b in pairs:
            if below[b] < below[a] + 1:
                below[b] = below[a] + 1
                moved = True
            if above[a] < above[b] + 1:
                above[a] = above[b] + 1
                moved = True
        if not moved:
            break
    dom = [0] * m
    for i in range(m):
        lo = below[i] + 1
        hi = n - above[i]
        mask = ((1 << hi) - 1) & ~((1 << (lo - 1)) - 1)
        g = grid[i]
        if g:
            mask &= 1 << (g - 1)
        dom[i] = mask
    return dom


def solve_one(n, grid, pairs):
    """grid: flat list of N*N ints (0 blank); pairs: (a, b) with a < b.
    Returns the flat solved grid as a list of ints."""
    units, peers, full = _layout(n)
    succ = [[] for _ in range(n * n)]
    pred = [[] for _ in range(n * n)]
    degree = [0] * (n * n)
    for a, b in pairs:
        succ[a].append(b)
        pred[b].append(a)
        degree[a] += 1
        degree[b] += 1
    ctx = (units, peers, succ, pred, full)
    dom = _initial_domains(n, grid, pairs)
    if 0 in dom or not _propagate(dom, n, ctx, range(n * n)):
        return None
    solved = _search(dom, n, ctx, degree)
    if solved is None:
        return None
    return [d.bit_length() for d in solved]


def solve_text(data):
    nums = list(map(int, data.split()))
    if not nums:
        return ""
    pos = 1
    out_lines = []
    for _ in range(nums[0]):
        n = nums[pos]
        k = nums[pos + 1]
        pos += 2
        m = n * n
        grid = nums[pos:pos + m]
        pos += m
        pairs = []
        for _ in range(k):
            r1, c1, r2, c2 = nums[pos:pos + 4]
            pos += 4
            pairs.append((r1 * n + c1, r2 * n + c2))
        solved = solve_one(n, grid, pairs)
        for r in range(n):
            out_lines.append(" ".join(map(str, solved[r * n:r * n + n])))
    return "\n".join(out_lines) + "\n"


def main():
    cases = []
    if os.path.isdir("/input"):
        cases = sorted(f for f in os.listdir("/input") if f.endswith(".in"))
    if cases:
        os.makedirs("/output", exist_ok=True)
        for name in cases:
            with open(os.path.join("/input", name), "rb") as fh:
                result = solve_text(fh.read())
            with open(os.path.join("/output", name[:-3] + ".out"), "w") as fh:
                fh.write(result)
    elif len(sys.argv) > 1:
        with open(sys.argv[1], "rb") as fh:
            sys.stdout.write(solve_text(fh.read()))
    else:
        sys.stdout.write(solve_text(sys.stdin.buffer.read()))


if __name__ == "__main__":
    main()

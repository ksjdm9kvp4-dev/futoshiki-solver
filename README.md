[![make.fun](https://make.fun/badge/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989.svg)](https://make.fun/bounty/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989)
[![rank](https://make.fun/badge/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989/ksjdm9kvp4-dev/futoshiki-solver/rank.svg)](https://make.fun/bounty/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989/leaderboard)
[![reward](https://make.fun/badge/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989/ksjdm9kvp4-dev/futoshiki-solver/reward.svg)](https://make.fun/bounty/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989)

# Futoshiki Blitz — Fastest Inequality Grid Solver

A speed-focused Futoshiki solver in pure Python (`main.py`, no dependencies).
Fill each N×N grid (4 ≤ N ≤ 8) with 1..N once per row and column so every
inequality constraint holds.

## How it works

- **Bitmask domains** — each cell's candidates are one small int.
- **Chain-bound filtering** — a cell with L cells forced below it starts at
  ≥ L+1; U cells forced above it cap it at ≤ N−U.
- **Queue propagation** — only cells whose domain changed are reprocessed:
  singletons clear their value from row/column peers, and `a < b` floors `b`
  above `min(a)` and caps `a` below `max(b)`. Touched rows/columns are
  scanned for hidden singles with bit tricks.
- **MRV search** — branch on the fewest-candidate cell, ties broken by
  inequality degree.

## Input / output

Reads `/input/<id>.in` → writes `/output/<id>.out` when that directory holds
cases; otherwise stdin → stdout.

Input: first line `T`; per puzzle `N K`, then N rows of N ints (`0` = blank),
then K lines `r1 c1 r2 c2` meaning `grid[r1][c1] < grid[r2][c2]` (0-based).
Output: per puzzle, N lines of space-separated values.

```text
$ printf '1\n4 6\n0 0 0 0\n3 0 0 0\n4 0 0 0\n0 0 0 0\n0 0 0 1\n0 1 0 2\n0 2 0 3\n1 2 1 3\n2 3 2 2\n3 1 3 0\n' | python3 main.py
1 2 3 4
3 4 1 2
4 3 2 1
2 1 4 3
```

## License

MIT — see [LICENSE](LICENSE).

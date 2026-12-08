"""Exact 0/1 knapsack solver for the make.fun "0/1 Knapsack Blitz" bounty.

Reads one batch of cases from /input/<id>.in (the only file in /input) and
writes one maximum total value per line to /output/<id>.out.  Standard
library only, no network.

Method choice per case (n = usable items, weight <= W, value > 0):
  * total usable weight <= W  -> every usable item fits, answer is the sum
  * n <= 30                  -> meet in the middle with Pareto pruning
  * n * W <= 2,000,000       -> DP over capacity (equal items grouped and
                                binary-split first)
  * n * total value <= 2e6   -> DP over values (min weight per value)
  * otherwise                -> exact Pareto-frontier fallback

Input dirs can be overridden for local testing with MAKEFUN_INPUT_DIR and
MAKEFUN_OUTPUT_DIR (defaults /input and /output).
"""

import bisect
import os
import sys

CAP_LIMIT = 2_000_000
VAL_LIMIT = 2_000_000


def _prune(pairs):
    """Keep only non-dominated (weight, value) pairs, sorted by weight.

    pairs must already be sorted by weight (ties: value ascending).  A pair
    survives when its value beats every lighter-or-equal pair's value.
    """
    out = []
    best = -1
    for w, v in pairs:
        if v > best:
            out.append((w, v))
            best = v
    return out


def _mitm(items, W):
    """Meet in the middle for n <= 30, with Pareto pruning of each half."""
    half = len(items) // 2
    left, right = items[:half], items[half:]

    def enum(part):
        subs = [(0, 0)]
        for w, v in part:
            subs += [(sw + w, sv + v) for sw, sv in subs if sw + w <= W]
        subs.sort()
        return _prune(subs)

    L = enum(left)
    R = enum(right)
    rw = [p[0] for p in R]
    rv = [p[1] for p in R]
    best = 0
    for lw, lv in L:
        j = bisect.bisect_right(rw, W - lw) - 1
        if j >= 0:
            tot = lv + rv[j]
            if tot > best:
                best = tot
    return best


def _grouped(items):
    """Binary-split identical (weight, value) items into pseudo-items.

    c identical items become O(log c) pseudo-items of 1, 2, 4, ... copies,
    which a 0/1 DP can take at most once each while reproducing every count.
    """
    counts = {}
    for w, v in items:
        counts[(w, v)] = counts.get((w, v), 0) + 1
    pseudo = []
    for (w, v), c in counts.items():
        k = 1
        while c:
            take = k if k < c else c
            pseudo.append((w * take, v * take))
            c -= take
            k <<= 1
    return pseudo


def _dp_capacity(items, W):
    """DP over capacity: dp[c] = best value with total weight exactly <= c."""
    cap = W
    dp = [0] * (cap + 1)
    for w, v in _grouped(items):
        if w > cap:
            continue
        # shifted[c] = old dp[c-w] + v; both lists are built before the
        # assignment, so each pseudo-item is used at most once.
        shifted = [x + v for x in dp[:cap + 1 - w]]
        dp[w:] = [a if a >= b else b for a, b in zip(dp[w:], shifted)]
    return dp[cap]


def _dp_values(items, W, total_v):
    """DP over values: dp[v] = min weight achieving total value v."""
    INF = 1 << 62
    dp = [INF] * (total_v + 1)
    dp[0] = 0
    for w, v in _grouped(items):
        # shifted[x] = old dp[x-v] + w; built before the assignment, so
        # each pseudo-item is used at most once.
        shifted = [x + w for x in dp[:total_v + 1 - v]]
        dp[v:] = [a if a <= b else b for a, b in zip(dp[v:], shifted)]
    for v in range(total_v, -1, -1):
        if dp[v] <= W:
            return v
    return 0


def _frontier(items, W):
    """Exact Pareto-frontier method, used only as a safety net.

    Keeps the list of (weight, value) pairs no other pair beats, item by
    item.  Exact for any input; only reached when a case meets none of the
    fast bounds, which the bounty guarantees never happens.
    """
    front = [(0, 0)]
    for w, v in items:
        add = [(fw + w, fv + v) for fw, fv in front if fw + w <= W]
        front = _prune(sorted(front + add))
    return front[-1][1]


def solve_case(items, W):
    """items: usable (weight, value) pairs with value > 0.  Returns the max."""
    n = len(items)
    if n == 0:
        return 0
    total_w = 0
    total_v = 0
    for w, v in items:
        total_w += w
        total_v += v
    if total_w <= W:
        return total_v
    if n <= 30:
        return _mitm(items, W)
    if n * W <= CAP_LIMIT:
        return _dp_capacity(items, W)
    if n * total_v <= VAL_LIMIT:
        return _dp_values(items, W, total_v)
    return _frontier(items, W)


def solve(nums):
    """nums: flat list of all ints from the input file.  Returns answers."""
    t = nums[0]
    i = 1
    out = []
    for _ in range(t):
        n_in, W = nums[i], nums[i + 1]
        i += 2
        items = []
        for _ in range(n_in):
            w, v = nums[i], nums[i + 1]
            i += 2
            if w <= W and v:
                items.append((w, v))
        out.append(str(solve_case(items, W)))
    return out


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    names = [f for f in os.listdir(in_dir) if f.endswith(".in")]
    if not names:
        return
    name = names[0]
    case_id = name[:-3]
    with open(os.path.join(in_dir, name), "rb") as fh:
        data = fh.read()
    nums = list(map(int, data.split()))
    answers = solve(nums)
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, case_id + ".out"), "w") as fh:
        fh.write("\n".join(answers))
        fh.write("\n")


if __name__ == "__main__":
    main()

import math

# -----------------------------
# Parameters (EDIT THESE)
# -----------------------------
N = 2**18  # number of Merkle leaves (round 0)
q = 128  # number of queries (round 0)

# Candidate arities to test
ARITIES = [2, 4, 8, 16]

# Max levels from root to test (top levels only)
MAX_TOP_LEVELS = 10

# Gas constants
KECCAK_BINARY = 42  # keccak(left||right)
KECCAK_R_BASE = lambda r: 30 + 6 * r
CALLDATA_BYTES32 = 512  # gas per extra bytes32


# -----------------------------
# Helper functions
# -----------------------------
def p_nonempty(s, N, q):
    return 1 - (1 - s / N) ** q


def keccak_savings_per_full_parent(r):
    return 36 * r - 72


# -----------------------------
# Main evaluation
# -----------------------------
print(f"N = {N}, q = {q}\n")

for r in ARITIES:
    if r == 2:
        continue  # binary baseline

    print(f"=== Testing arity r = {r} ===")

    t = int(math.log2(r))  # number of binary levels merged

    for L in range(1, MAX_TOP_LEVELS + 1):
        # subtree size at this boundary
        # top level L => subtree size s = N / 2^L
        s = N // (2**L)

        p = p_nonempty(s, N, q)

        P_full = p**r

        num_parents = N // (r * s)

        # Expected savings
        savings = num_parents * P_full * keccak_savings_per_full_parent(r)

        # Expected extra calldata (missing children)
        extra_children = num_parents * r * (1 - p)
        calldata_cost = extra_children * CALLDATA_BYTES32

        net = savings - calldata_cost

        print(
            f"L={L:2d} | s={s:7d} | "
            f"P_full={P_full: .4e} | "
            f"savings={savings: .1f} | "
            f"extra_cd={calldata_cost: .1f} | "
            f"net={net: .1f}"
        )

    print()

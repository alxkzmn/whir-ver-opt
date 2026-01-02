# Progressive Merkle Arity Analysis for WHIR / FRI

## Motivation

In Solidity verifiers for WHIR / FRI (e.g. https://github.com/privacy-ethereum/sol-whir), Merkle tree verification remains a dominant on-chain cost[^1] after potential arithmetic batching optimizations. This could be relevant for small-field implementations (e.g. WHIR on KoalaBear[^2]), where field arithmetic can be aggressively packed but Merkle verification is still dominated by `keccak256` calls.

[^1]: https://ethresear.ch/t/on-the-gas-efficiency-of-the-whir-polynomial-commitment-scheme/21301
[^2]: https://github.com/leanEthereum/leanMultisig

_The question addressed here is whether Merkle verification cost could be reduced by increasing the arity of the Merkle tree near the root._

When using multiproofs[^3][^4], queried leaves are expected to be uniformly distributed. This suggests that near the root, most internal nodes are already present in the proof frontier, potentially allowing higher-arity hashing without requiring additional authentication data.

[^3]: https://github.com/dmpierre/whir/blob/feat/evm-verifier/src/evm_utils/evm_merkle.rs
[^4]: https://github.com/privacy-ethereum/sol-whir/blob/main/src/merkle/MerkleVerifier.sol

This repository provides a small Python script that evaluates this idea quantitatively for concrete parameters $(N, q)$.

---

## Model

Parameters:

- $N$: number of Merkle leaves
- $q$: number of verifier queries
- $r$: candidate Merkle arity ($r \in \{4,8,16,\dots\}$)

The script evaluates, per level near the root:

- the probability that an $r$-ary parent is fully populated by queried subtrees,
- the expected number of `keccak256` invocations saved relative to a binary Merkle tree,
- the expected amount of additional calldata if some children are missing,
- the resulting net gas effect.

Assumptions:

- queries are uniformly random (Fiat–Shamir),
- the arity schedule is fixed at compile time.

---

## Findings

### Density of queried subtrees

For $q$ uniformly random queries in a binary Merkle tree, the number of levels near the root where most subtrees are non-empty is approximately

$$
\text{dense levels} \approx \log_2 q .
$$

Below these levels, the tree becomes sparse. Applying higher arity outside this region necessarily requires additional authentication data.

---

### Feasible region for progressive arity

Imposing a conservative requirement that no additional calldata be required with overwhelming probability (e.g. $P_{\text{full}} \ge 0.999$) restricts higher arity to the dense region near the root.

For $N = 2^{18}$ and $q = 128$:

- $r = 4$ is safe for approximately the top 3 levels,
- $r = 8$ is safe for approximately the top 2 levels,
- $r = 16$ is safe for approximately the top 1 level.

Outside this region, the probability of missing children grows rapidly.

---

### Bounded savings

Even at 128-bit soundness (e.g. $q = 128$), the number of internal nodes in the dense region is small. Consequently, the total number of `keccak256` calls that can be eliminated is strictly bounded.

In practice, progressive arity saves at most a few hundred gas. It is a valid but second-order optimization.

---

### Fixed arity schedules

The suggested engineering approach is:

- choose a fixed arity schedule at compile time,
- apply higher arity only where full population is overwhelmingly likely,
- never allow additional calldata.

A representative schedule is:

- 4-ary hashing for the top $\sim 3$ levels,
- binary Merkle tree everywhere else.

This captures essentially all available benefit while keeping the verifier simple and predictable.

---

## Example run

The following output corresponds to:

- $N = 2^{18}$
- $q = 128$

```bash
N = 262144, q = 128

=== Testing arity r = 4 ===
L= 1 | s= 131072 | P_full= 1.0000e+00 | savings= 0.0 | extra_cd= 0.0 | net= 0.0
L= 2 | s=  65536 | P_full= 1.0000e+00 | savings= 72.0 | extra_cd= 0.0 | net= 72.0
L= 3 | s=  32768 | P_full= 1.0000e+00 | savings= 144.0 | extra_cd= 0.0 | net= 144.0
L= 4 | s=  16384 | P_full= 9.9897e-01 | savings= 287.7 | extra_cd= 2.1 | net= 285.6
L= 5 | s=   8192 | P_full= 9.3302e-01 | savings= 537.4 | extra_cd= 281.5 | net= 255.9
L= 6 | s=   4096 | P_full= 5.6448e-01 | savings= 650.3 | extra_cd= 4365.2 | net=-3714.9
L= 7 | s=   2048 | P_full= 1.6112e-01 | savings= 371.2 | extra_cd= 24014.9 | net=-23643.6
L= 8 | s=   1024 | P_full= 2.4114e-02 | savings= 111.1 | extra_cd= 79421.4 | net=-79310.3
L= 9 | s=    512 | P_full= 2.4023e-03 | savings= 22.1 | extra_cd= 204108.1 | net=-204085.9
L=10 | s=    256 | P_full= 1.9098e-04 | savings= 3.5 | extra_cd= 462654.3 | net=-462650.8

=== Testing arity r = 8 ===
L= 1 | s= 131072 | P_full= 1.0000e+00 | savings= 0.0 | extra_cd= 0.0 | net= 0.0
L= 2 | s=  65536 | P_full= 1.0000e+00 | savings= 0.0 | extra_cd= 0.0 | net= 0.0
L= 3 | s=  32768 | P_full= 1.0000e+00 | savings= 216.0 | extra_cd= 0.0 | net= 216.0
L= 4 | s=  16384 | P_full= 9.9793e-01 | savings= 431.1 | extra_cd= 2.1 | net= 429.0
L= 5 | s=   8192 | P_full= 8.7052e-01 | savings= 752.1 | extra_cd= 281.5 | net= 470.6
L= 6 | s=   4096 | P_full= 3.1863e-01 | savings= 550.6 | extra_cd= 4365.2 | net=-3814.6
L= 7 | s=   2048 | P_full= 2.5961e-02 | savings= 89.7 | extra_cd= 24014.9 | net=-23925.1
L= 8 | s=   1024 | P_full= 5.8147e-04 | savings= 4.0 | extra_cd= 79421.4 | net=-79417.4
L= 9 | s=    512 | P_full= 5.7711e-06 | savings= 0.1 | extra_cd= 204108.1 | net=-204108.0
L=10 | s=    256 | P_full= 3.6474e-08 | savings= 0.0 | extra_cd= 462654.3 | net=-462654.3

=== Testing arity r = 16 ===
L= 1 | s= 131072 | P_full= 1.0000e+00 | savings= 0.0 | extra_cd= 0.0 | net= 0.0
L= 2 | s=  65536 | P_full= 1.0000e+00 | savings= 0.0 | extra_cd= 0.0 | net= 0.0
L= 3 | s=  32768 | P_full= 1.0000e+00 | savings= 0.0 | extra_cd= 0.0 | net= 0.0
L= 4 | s=  16384 | P_full= 9.9587e-01 | savings= 501.9 | extra_cd= 2.1 | net= 499.8
L= 5 | s=   8192 | P_full= 7.5781e-01 | savings= 763.9 | extra_cd= 281.5 | net= 482.3
L= 6 | s=   4096 | P_full= 1.0153e-01 | savings= 204.7 | extra_cd= 4365.2 | net=-4160.5
L= 7 | s=   2048 | P_full= 6.7395e-04 | savings= 2.7 | extra_cd= 24014.9 | net=-24012.1
L= 8 | s=   1024 | P_full= 3.3810e-07 | savings= 0.0 | extra_cd= 79421.4 | net=-79421.4
L= 9 | s=    512 | P_full= 3.3305e-11 | savings= 0.0 | extra_cd= 204108.1 | net=-204108.1
L=10 | s=    256 | P_full= 1.3304e-15 | savings= 0.0 | extra_cd= 462654.3 | net=-462654.3
```

---

## Calldata cost considerations

Any sibling node in the authentication path that cannot be computed from the proof frontier costs

$$
G_{\text{calldata}}(\text{bytes32}) = 32 \cdot 16 = 512 \text{ gas}.
$$

By comparison, a binary Merkle hash
(`keccak(left || right)`, 64 bytes) costs

$$
G_{\text{keccak,binary}} = 30 + 6 \cdot 2 = 42 \text{ gas}.
$$

Thus, one additional calldata element costs approximately

$$
\frac{512}{42} \approx 12\times
$$

more gas than an entire binary Merkle hash. As a result, even a single missing child at a higher-arity node overwhelms any `keccak256` savings. This enforces a strict rule: higher arity is acceptable only when additional calldata is overwhelmingly unlikely.

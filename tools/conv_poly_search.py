#!/usr/bin/env python3
"""
Search low-rate convolutional generator sets by maximizing free distance.

This script is used to derive reproducible polynomial sets for the PHYSEC
convolutional codec. Current default: K=7, rate 1/15.
"""

import argparse
import random
from heapq import heappop, heappush
from typing import Dict, List, Sequence, Tuple


def reverse_bits(num_bits: int, value: int) -> int:
    out = 0
    for _ in range(num_bits):
        out = (out << 1) | (value & 0x1)
        value >>= 1
    return out


def build_transition_bit_tables(
    constraint: int, all_polynomials: Sequence[int]
) -> Dict[int, List[int]]:
    num_states = 1 << (constraint - 1)
    bit_by_poly: Dict[int, List[int]] = {}
    for poly in all_polynomials:
        reversed_poly = reverse_bits(constraint, poly)
        bits = [0] * (num_states * 2)
        for state in range(num_states):
            for input_bit in (0, 1):
                reg = state | (input_bit << (constraint - 1))
                parity = 0
                mask = reversed_poly
                for _ in range(constraint):
                    parity ^= (reg & 1) & (mask & 1)
                    reg >>= 1
                    mask >>= 1
                bits[state * 2 + input_bit] = parity & 0x1
        bit_by_poly[poly] = bits
    return bit_by_poly


def build_next_state_table(constraint: int) -> List[List[int]]:
    num_states = 1 << (constraint - 1)
    table: List[List[int]] = [[0, 0] for _ in range(num_states)]
    for state in range(num_states):
        table[state][0] = state >> 1
        table[state][1] = (state >> 1) | (1 << (constraint - 2))
    return table


def free_distance(
    polynomials: Sequence[int],
    bit_by_poly: Dict[int, List[int]],
    next_state: List[List[int]],
) -> int:
    num_states = len(next_state)
    weight0 = [0] * num_states
    weight1 = [0] * num_states

    for poly in polynomials:
        table = bit_by_poly[poly]
        for state in range(num_states):
            weight0[state] += table[state * 2]
            weight1[state] += table[state * 2 + 1]

    # Force first bit to 1 so the path diverges from the all-zero path.
    start_state = next_state[0][1]
    start_cost = weight1[0]
    inf = 10**9
    dist = [inf] * num_states
    dist[start_state] = start_cost
    pq: List[Tuple[int, int]] = [(start_cost, start_state)]

    while pq:
        cost, state = heappop(pq)
        if cost != dist[state]:
            continue
        if state == 0:
            return cost

        state0 = next_state[state][0]
        cost0 = cost + weight0[state]
        if cost0 < dist[state0]:
            dist[state0] = cost0
            heappush(pq, (cost0, state0))

        state1 = next_state[state][1]
        cost1 = cost + weight1[state]
        if cost1 < dist[state1]:
            dist[state1] = cost1
            heappush(pq, (cost1, state1))

    return dist[0]


def steepest_hill_climb(
    initial: Sequence[int],
    all_polynomials: Sequence[int],
    bit_by_poly: Dict[int, List[int]],
    next_state: List[List[int]],
) -> Tuple[int, List[int]]:
    current = sorted(initial)
    current_score = free_distance(current, bit_by_poly, next_state)

    while True:
        in_set = set(current)
        best_score = current_score
        best_neighbor: List[int] = []
        for remove_poly in current:
            base = [p for p in current if p != remove_poly]
            for add_poly in all_polynomials:
                if add_poly in in_set:
                    continue
                candidate = sorted(base + [add_poly])
                score = free_distance(candidate, bit_by_poly, next_state)
                if score > best_score:
                    best_score = score
                    best_neighbor = candidate

        if not best_neighbor:
            return current_score, current
        current = best_neighbor
        current_score = best_score


def format_poly_list(polynomials: Sequence[int], width: int) -> str:
    lines = ["{"]
    for poly in polynomials:
        lines.append(f"    0b{poly:0{width}b},")
    lines.append("}")
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Find high free-distance rate-1/n generator sets."
    )
    parser.add_argument("--constraint", type=int, default=7)
    parser.add_argument("--outputs", type=int, default=15)
    parser.add_argument("--restarts", type=int, default=120)
    parser.add_argument("--seed", type=int, default=2)
    parser.add_argument(
        "--evaluate",
        type=int,
        nargs="+",
        help="Evaluate the given polynomial set instead of searching.",
    )
    args = parser.parse_args()

    all_polys = list(range(1, 1 << args.constraint))
    bit_by_poly = build_transition_bit_tables(args.constraint, all_polys)
    next_state = build_next_state_table(args.constraint)

    if args.evaluate:
        candidate = sorted(args.evaluate)
        score = free_distance(candidate, bit_by_poly, next_state)
        print(f"d_free={score}")
        print("polynomials(decimal):", candidate)
        print("polynomials(octal):", [oct(v) for v in candidate])
        print("polynomials(c++):")
        print(format_poly_list(candidate, args.constraint))
        return

    rng = random.Random(args.seed)
    best_score = -1
    best_set: List[int] = []
    for restart in range(args.restarts):
        initial = rng.sample(all_polys, args.outputs)
        score, candidate = steepest_hill_climb(
            initial, all_polys, bit_by_poly, next_state
        )
        if score > best_score:
            best_score = score
            best_set = candidate
            print(
                f"restart={restart} new_best_d_free={best_score} "
                f"polynomials={best_set}"
            )

    print("best_d_free:", best_score)
    print("best_polynomials_decimal:", best_set)
    print("best_polynomials_octal:", [oct(v) for v in best_set])
    print("best_polynomials_cxx:")
    print(format_poly_list(best_set, args.constraint))


if __name__ == "__main__":
    main()

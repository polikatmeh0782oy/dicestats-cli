'''Dice roll statistics for tabletop expressions such as 3d6.'''

from __future__ import annotations

import argparse
import json
import random
import re
import sys
from pathlib import Path
from typing import Iterable

DICE_RE = re.compile(r'^([0-9]{1,3})d([0-9]{1,4})$', re.IGNORECASE)
MAX_DICE = 100
MAX_SIDES = 1000
MIN_ROLLS = 1
MAX_ROLLS = 1_000_000


class DiceError(ValueError):
    '''Raised when a dice expression or option is invalid.'''


def parse_expression(expression: str) -> tuple[int, int]:
    text = expression.strip().lower()
    match = DICE_RE.fullmatch(text)
    if not match:
        raise DiceError(f'expected NdM expression, got {expression!r}')
    dice = int(match.group(1))
    sides = int(match.group(2))
    if not 1 <= dice <= MAX_DICE:
        raise DiceError(f'dice count must be between 1 and {MAX_DICE}')
    if not 2 <= sides <= MAX_SIDES:
        raise DiceError(f'side count must be between 2 and {MAX_SIDES}')
    return dice, sides


def positive_int(value: str) -> int:
    try:
        number = int(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError('must be an integer') from exc
    if not MIN_ROLLS <= number <= MAX_ROLLS:
        raise argparse.ArgumentTypeError(f'must be between {MIN_ROLLS} and {MAX_ROLLS}')
    return number


def simulate(dice: int, sides: int, rolls: int, seed: int | None = None) -> list[int]:
    if rolls < MIN_ROLLS:
        raise DiceError('roll count must be positive')
    rng = random.Random(seed)
    totals = []
    for _ in range(rolls):
        total = 0
        for _ in range(dice):
            total += rng.randint(1, sides)
        totals.append(total)
    return totals


def summarize(values: Iterable[int]) -> dict[str, float | int]:
    data = list(values)
    if not data:
        raise DiceError('cannot summarize an empty sample')
    count = len(data)
    total = sum(data)
    mean = total / count
    variance = sum((value - mean) ** 2 for value in data) / count
    return {
        'rolls': count,
        'total': total,
        'mean': mean,
        'variance': variance,
        'stdev': variance ** 0.5,
        'minimum': min(data),
        'maximum': max(data),
    }


def face_counts(values: Iterable[int]) -> dict[int, int]:
    counts: dict[int, int] = {}
    for value in values:
        counts[value] = counts.get(value, 0) + 1
    return counts


def histogram(values: Iterable[int], width: int = 40) -> list[str]:
    if width < 1:
        raise DiceError('histogram width must be positive')
    counts = face_counts(values)
    if not counts:
        raise DiceError('cannot histogram an empty sample')
    peak = max(counts.values())
    lines = []
    for face in sorted(counts):
        count = counts[face]
        bar_len = max(1, round(count / peak * width))
        bar = '#' * bar_len
        lines.append(f'{face:>4} | {bar:<{width}} {count:>6}')
    return lines


def build_payload(expression: str, values: list[int], seed: int | None) -> dict[str, object]:
    summary = summarize(values)
    return {
        'expression': expression,
        'seed': seed,
        'summary': summary,
        'counts': {str(face): count for face, count in sorted(face_counts(values).items())},
    }


def format_report(expression: str, values: list[int], seed: int | None) -> str:
    summary = summarize(values)
    lines = [
        f'Dice: {expression}',
        f"Rolls: {summary['rolls']}",
        f"Seed: {seed if seed is not None else 'random'}",
        f"Mean: {summary['mean']:.3f}",
        f"Stdev: {summary['stdev']:.3f}",
        f"Range: {summary['minimum']}..{summary['maximum']}",
        '',
        'Total | Frequency',
        '------+----------',
    ]
    lines.extend(histogram(values))
    return chr(10).join(lines)


def write_json(path: Path, payload: dict[str, object]) -> None:
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + chr(10), encoding='utf-8')


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog='dicestats', description='Simulate dice rolls and print an ASCII histogram.')
    parser.add_argument('dice', help='dice expression such as 3d6')
    parser.add_argument('--rolls', type=positive_int, default=1000, help='number of simulated rolls')
    parser.add_argument('--seed', type=int, default=None, help='seed for reproducible output')
    parser.add_argument('--json', dest='json_path', type=Path, default=None, help='write a JSON summary to this path')
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        dice, sides = parse_expression(args.dice)
        values = simulate(dice, sides, args.rolls, args.seed)
        report = format_report(args.dice, values, args.seed)
    except DiceError as exc:
        print(f'dicestats: {exc}', file=sys.stderr)
        return 2
    print(report)
    if args.json_path is not None:
        try:
            write_json(args.json_path, build_payload(args.dice, values, args.seed))
        except OSError as exc:
            print(f'dicestats: cannot write JSON: {exc}', file=sys.stderr)
            return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

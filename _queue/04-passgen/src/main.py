"""passgen - strong passwords and passphrases.

Uses ``secrets``, not ``random``: ``random`` is a Mersenne Twister and its output
is predictable once you see enough of it, which is exactly what a password must
not be.
"""
from __future__ import annotations

import argparse
import math
import secrets
import string
import sys

AMBIGUOUS = "Il1O0o"
LOWER = string.ascii_lowercase
UPPER = string.ascii_uppercase
DIGITS = string.digits
SYMBOLS = "!@#$%^&*()-_=+[]{};:,.?/"

WORDS = (
    "amber anchor apple arrow autumn badger bamboo basil beacon birch bishop "
    "bottle bridge bronze cabin candle canvas cedar chalk cinder cobalt copper "
    "coral cotton crane crystal daisy delta ember falcon fennel fern flint "
    "forest fossil garden ginger glacier granite harbor hazel heron hollow "
    "indigo island ivory jasper juniper kettle lantern lemon lilac linen "
    "lunar maple marble meadow meteor mint mirror nectar nickel north oak "
    "obsidian ocean olive onyx opal orchard pebble pepper pine planet plum "
    "prairie quartz quill raven reef river robin saffron sage sand sapphire "
    "shadow silver slate solar spruce star stone summit sunset thistle thunder "
    "timber topaz tulip umber valley velvet violet walnut willow winter zephyr"
).split()


def clean(pool: str) -> str:
    """Drop characters that are easy to confuse when read aloud."""
    return "".join(char for char in pool if char not in AMBIGUOUS)


def generate(length: int = 20, upper: bool = True, digits: bool = True,
             symbols: bool = True, avoid_ambiguous: bool = True) -> str:
    """A password of exactly ``length`` characters with at least one from each class."""
    if length < 4:
        raise ValueError("length must be at least 4")

    pools = [clean(LOWER) if avoid_ambiguous else LOWER]
    if upper:
        pools.append(clean(UPPER) if avoid_ambiguous else UPPER)
    if digits:
        pools.append(clean(DIGITS) if avoid_ambiguous else DIGITS)
    if symbols:
        pools.append(SYMBOLS)

    everything = "".join(pools)
    if length < len(pools):
        raise ValueError("length must be at least the number of character classes")

    chars = [secrets.choice(pool) for pool in pools]
    chars.extend(secrets.choice(everything) for _ in range(length - len(pools)))
    secrets.SystemRandom().shuffle(chars)
    return "".join(chars)


def passphrase(words: int = 4, separator: str = "-", capitalise: bool = True) -> str:
    """A passphrase of ``words`` words, each picked independently."""
    if words < 2:
        raise ValueError("a passphrase needs at least two words")
    picked = [secrets.choice(WORDS) for _ in range(words)]
    if capitalise:
        picked = [word.capitalize() for word in picked]
    return separator.join(picked)


def entropy_bits(pool_size: int, length: int) -> float:
    """log2(pool_size) * length - what an attacker has to guess through."""
    if pool_size <= 1 or length <= 0:
        return 0.0
    return round(length * math.log(pool_size, 2), 1)


def password_entropy(length: int, upper: bool = True, digits: bool = True,
                     symbols: bool = True, avoid_ambiguous: bool = True) -> float:
    pools = [clean(LOWER) if avoid_ambiguous else LOWER]
    if upper:
        pools.append(clean(UPPER) if avoid_ambiguous else UPPER)
    if digits:
        pools.append(clean(DIGITS) if avoid_ambiguous else DIGITS)
    if symbols:
        pools.append(SYMBOLS)
    return entropy_bits(len("".join(pools)), length)


def verdict(bits: float) -> str:
    if bits < 50:
        return "weak"
    if bits < 70:
        return "ok"
    if bits < 90:
        return "strong"
    return "very strong"


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="passgen",
        description="Generate a strong password or passphrase, and show its entropy.",
    )
    parser.add_argument("-l", "--length", type=int, default=20, help="password length (default: 20)")
    parser.add_argument("-n", "--count", type=int, default=1, help="how many to print (default: 1)")
    parser.add_argument("--no-upper", action="store_true", help="no uppercase letters")
    parser.add_argument("--no-digits", action="store_true", help="no digits")
    parser.add_argument("--no-symbols", action="store_true", help="no symbols")
    parser.add_argument("--allow-ambiguous", action="store_true", help="keep I l 1 O 0 o")
    parser.add_argument("--phrase", type=int, metavar="WORDS", help="make a passphrase of WORDS words")
    parser.add_argument("--separator", default="-", help="passphrase separator (default: -)")
    parser.add_argument("--no-entropy", action="store_true", help="print only the secret")
    parser.add_argument("--version", action="version", version="passgen 0.1.0")
    args = parser.parse_args(argv)

    if args.count < 1:
        print("passgen: --count must be at least 1", file=sys.stderr)
        return 2

    try:
        # DT-20261215-042: `--phrase 0` was falsy, so the flag was ignored.
        if args.phrase is not None:
            for _ in range(args.count):
                secret = passphrase(args.phrase, args.separator)
                if args.no_entropy:
                    print(secret)
                else:
                    bits = entropy_bits(len(WORDS), args.phrase)
                    print("{0}  ({1} bits, {2})".format(secret, bits, verdict(bits)))
            return 0

        bits = password_entropy(
            args.length,
            upper=not args.no_upper,
            digits=not args.no_digits,
            symbols=not args.no_symbols,
            avoid_ambiguous=not args.allow_ambiguous,
        )
        for _ in range(args.count):
            secret = generate(
                args.length,
                upper=not args.no_upper,
                digits=not args.no_digits,
                symbols=not args.no_symbols,
                avoid_ambiguous=not args.allow_ambiguous,
            )
            if args.no_entropy:
                print(secret)
            else:
                print("{0}  ({1} bits, {2})".format(secret, bits, verdict(bits)))
    except ValueError as exc:
        print("passgen: {0}".format(exc), file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())

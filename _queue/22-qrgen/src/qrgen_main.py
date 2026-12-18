"""qrgen - generate QR codes as PNG files or terminal blocks, standard library only.

A QR code is fully specified arithmetic: Reed-Solomon error correction over
GF(256), a bit stream, a fixed module layout and eight masks. That means a
generator needs no dependency, no network and no service - which is the point of
this tool. It writes a PNG (or prints blocks you can scan off the screen) for a
URL, a Wi-Fi password, a phone number or any other short text.

Implemented from ISO/IEC 18004: versions 1-40, error correction levels L/M/Q/H,
numeric, alphanumeric and byte (UTF-8) modes, automatic mask selection.
"""
from __future__ import annotations

import argparse
import json
import struct
import sys
import zlib

# --------------------------------------------------------------------------
# Errors
# --------------------------------------------------------------------------


class QrError(Exception):
    """A problem the caller can fix: bad input, or data that will not fit."""


class CapacityError(QrError):
    """The data does not fit in a QR code at the requested error correction."""


# --------------------------------------------------------------------------
# GF(256) arithmetic, primitive polynomial x^8 + x^4 + x^3 + x^2 + 1 (0x11D)
# --------------------------------------------------------------------------


def gf_mul(x: int, y: int) -> int:
    """Multiply two field elements."""
    z = 0
    for i in range(7, -1, -1):
        z = (z << 1) ^ ((z >> 7) * 0x11D)
        z ^= ((y >> i) & 1) * x
    return z


def rs_divisor(degree: int):
    """The Reed-Solomon generator polynomial of the given degree, high term first."""
    result = [0] * degree
    if degree:
        result[-1] = 1
    root = 1
    for _ in range(degree):
        for j in range(degree):
            result[j] = gf_mul(result[j], root)
            if j + 1 < degree:
                result[j] ^= result[j + 1]
        root = gf_mul(root, 0x02)
    return result


def rs_remainder(data, divisor):
    """The error correction codewords for one block of data codewords."""
    result = [0] * len(divisor)
    for byte in data:
        factor = byte ^ result.pop(0)
        result.append(0)
        for i, coefficient in enumerate(divisor):
            result[i] ^= gf_mul(coefficient, factor)
    return result


# --------------------------------------------------------------------------
# Capacity table: per version and error correction level, the number of error
# correction codewords per block and the (block count, data codewords) groups.
# Values are ISO/IEC 18004 Table 9. Every row is checked against the raw module
# count of its version by tests/test_main.py.
# --------------------------------------------------------------------------

ECC_LEVELS = ("L", "M", "Q", "H")

# Format information indicator for each level (not the same order as the names).
ECC_FORMAT_BITS = {"L": 1, "M": 0, "Q": 3, "H": 2}

VERSION_TABLE = {
    1: ((7, ((1, 19),)), (10, ((1, 16),)), (13, ((1, 13),)), (17, ((1, 9),))),
    2: ((10, ((1, 34),)), (16, ((1, 28),)), (22, ((1, 22),)), (28, ((1, 16),))),
    3: ((15, ((1, 55),)), (26, ((1, 44),)), (18, ((2, 17),)), (22, ((2, 13),))),
    4: ((20, ((1, 80),)), (18, ((2, 32),)), (26, ((2, 24),)), (16, ((4, 9),))),
    5: ((26, ((1, 108),)), (24, ((2, 43),)), (18, ((2, 15), (2, 16))), (22, ((2, 11), (2, 12)))),
    6: ((18, ((2, 68),)), (16, ((4, 27),)), (24, ((4, 19),)), (28, ((4, 15),))),
    7: ((20, ((2, 78),)), (18, ((4, 31),)), (18, ((2, 14), (4, 15))), (26, ((4, 13), (1, 14)))),
    8: ((24, ((2, 97),)), (22, ((2, 38), (2, 39))), (22, ((4, 18), (2, 19))), (26, ((4, 14), (2, 15)))),
    9: ((30, ((2, 116),)), (22, ((3, 36), (2, 37))), (20, ((4, 16), (4, 17))), (24, ((4, 12), (4, 13)))),
    10: ((18, ((2, 68), (2, 69))), (26, ((4, 43), (1, 44))), (24, ((6, 19), (2, 20))), (28, ((6, 15), (2, 16)))),
    11: ((20, ((4, 81),)), (30, ((1, 50), (4, 51))), (28, ((4, 22), (4, 23))), (24, ((3, 12), (8, 13)))),
    12: ((24, ((2, 92), (2, 93))), (22, ((6, 36), (2, 37))), (26, ((4, 20), (6, 21))), (28, ((7, 14), (4, 15)))),
    13: ((26, ((4, 107),)), (22, ((8, 37), (1, 38))), (24, ((8, 20), (4, 21))), (22, ((12, 11), (4, 12)))),
    14: ((30, ((3, 115), (1, 116))), (24, ((4, 40), (5, 41))), (20, ((11, 16), (5, 17))), (24, ((11, 12), (5, 13)))),
    15: ((22, ((5, 87), (1, 88))), (24, ((5, 41), (5, 42))), (30, ((5, 24), (7, 25))), (24, ((11, 12), (7, 13)))),
    16: ((24, ((5, 98), (1, 99))), (28, ((7, 45), (3, 46))), (24, ((15, 19), (2, 20))), (30, ((3, 15), (13, 16)))),
    17: ((28, ((1, 107), (5, 108))), (28, ((10, 46), (1, 47))), (28, ((1, 22), (15, 23))), (28, ((2, 14), (17, 15)))),
    18: ((30, ((5, 120), (1, 121))), (26, ((9, 43), (4, 44))), (28, ((17, 22), (1, 23))), (28, ((2, 14), (19, 15)))),
    19: ((28, ((3, 113), (4, 114))), (26, ((3, 44), (11, 45))), (26, ((17, 21), (4, 22))), (26, ((9, 13), (16, 14)))),
    20: ((28, ((3, 107), (5, 108))), (26, ((3, 41), (13, 42))), (30, ((15, 24), (5, 25))), (28, ((15, 15), (10, 16)))),
    21: ((28, ((4, 116), (4, 117))), (26, ((17, 42),)), (28, ((17, 22), (6, 23))), (30, ((19, 16), (6, 17)))),
    22: ((28, ((2, 111), (7, 112))), (28, ((17, 46),)), (30, ((7, 24), (16, 25))), (24, ((34, 13),))),
    23: ((30, ((4, 121), (5, 122))), (28, ((4, 47), (14, 48))), (30, ((11, 24), (14, 25))), (30, ((16, 15), (14, 16)))),
    24: ((30, ((6, 117), (4, 118))), (28, ((6, 45), (14, 46))), (30, ((11, 24), (16, 25))), (30, ((30, 16), (2, 17)))),
    25: ((26, ((8, 106), (4, 107))), (28, ((8, 47), (13, 48))), (30, ((7, 24), (22, 25))), (30, ((22, 15), (13, 16)))),
    26: ((28, ((10, 114), (2, 115))), (28, ((19, 46), (4, 47))), (28, ((28, 22), (6, 23))), (30, ((33, 16), (4, 17)))),
    27: ((30, ((8, 122), (4, 123))), (28, ((22, 45), (3, 46))), (30, ((8, 23), (26, 24))), (30, ((12, 15), (28, 16)))),
    28: ((30, ((3, 117), (10, 118))), (28, ((3, 45), (23, 46))), (30, ((4, 24), (31, 25))), (30, ((11, 15), (31, 16)))),
    29: ((30, ((7, 116), (7, 117))), (28, ((21, 45), (7, 46))), (30, ((1, 23), (37, 24))), (30, ((19, 15), (26, 16)))),
    30: ((30, ((5, 115), (10, 116))), (28, ((19, 47), (10, 48))), (30, ((15, 24), (25, 25))), (30, ((23, 15), (25, 16)))),
    31: ((30, ((13, 115), (3, 116))), (28, ((2, 46), (29, 47))), (30, ((42, 24), (1, 25))), (30, ((23, 15), (28, 16)))),
    32: ((30, ((17, 115),)), (28, ((10, 46), (23, 47))), (30, ((10, 24), (35, 25))), (30, ((19, 15), (35, 16)))),
    33: ((30, ((17, 115), (1, 116))), (28, ((14, 46), (21, 47))), (30, ((29, 24), (19, 25))), (30, ((11, 15), (46, 16)))),
    34: ((30, ((13, 115), (6, 116))), (28, ((14, 46), (23, 47))), (30, ((44, 24), (7, 25))), (30, ((59, 16), (1, 17)))),
    35: ((30, ((12, 121), (7, 122))), (28, ((12, 47), (26, 48))), (30, ((39, 24), (14, 25))), (30, ((22, 15), (41, 16)))),
    36: ((30, ((6, 121), (14, 122))), (28, ((6, 47), (34, 48))), (30, ((46, 24), (10, 25))), (30, ((2, 15), (64, 16)))),
    37: ((30, ((17, 122), (4, 123))), (28, ((29, 46), (14, 47))), (30, ((49, 24), (10, 25))), (30, ((24, 15), (46, 16)))),
    38: ((30, ((4, 122), (18, 123))), (28, ((13, 46), (32, 47))), (30, ((48, 24), (14, 25))), (30, ((42, 15), (32, 16)))),
    39: ((30, ((20, 117), (4, 118))), (28, ((40, 47), (7, 48))), (30, ((43, 24), (22, 25))), (30, ((10, 15), (67, 16)))),
    40: ((30, ((19, 118), (6, 119))), (28, ((18, 47), (31, 48))), (30, ((34, 24), (34, 25))), (30, ((20, 15), (61, 16)))),
}

# Mode indicator bits and the character count indicator width per version group.
MODES = {"numeric": 0b0001, "alnum": 0b0010, "byte": 0b0100}
COUNT_BITS = {
    "numeric": (10, 12, 14),
    "alnum": (9, 11, 13),
    "byte": (8, 16, 16),
}
ALNUM_CHARS = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ $%*+-./:"


def raw_data_modules(version: int) -> int:
    """The number of modules available for data and error correction, before /8."""
    result = (16 * version + 128) * version + 64
    if version >= 2:
        count = version // 7 + 2
        result -= (25 * count - 10) * count - 55
        if version >= 7:
            result -= 36
    return result


def data_codewords(version: int, ecc: str) -> int:
    """Total data codewords for a version and level."""
    _ec_per_block, groups = VERSION_TABLE[version][ECC_LEVELS.index(ecc)]
    return sum(count * size for count, size in groups)


def total_codewords(version: int, ecc: str) -> int:
    """Total codewords (data plus error correction) for a version and level."""
    ec_per_block, groups = VERSION_TABLE[version][ECC_LEVELS.index(ecc)]
    return sum(count * (size + ec_per_block) for count, size in groups)


def alignment_positions(version: int):
    """Centre coordinates of the alignment patterns, in ascending order."""
    if version == 1:
        return []
    count = version // 7 + 2
    step = 26 if version == 32 else (version * 4 + count * 2 + 1) // (count * 2 - 2) * 2
    result = [6]
    position = version * 4 + 10
    for _ in range(count - 1):
        result.insert(1, position)
        position -= step
    return result


# --------------------------------------------------------------------------
# Choosing a mode and a version
# --------------------------------------------------------------------------


def pick_mode(data: str) -> str:
    """The most compact mode that can carry this text."""
    if data and data.isdigit() and data.isascii():
        return "numeric"
    if data and all(char in ALNUM_CHARS for char in data):
        return "alnum"
    return "byte"


def payload_bits(mode: str, data: str) -> int:
    """Bits the payload itself occupies, before the mode and count indicators."""
    if mode == "numeric":
        groups, rest = divmod(len(data), 3)
        return groups * 10 + (0, 4, 7)[rest]
    if mode == "alnum":
        pairs, rest = divmod(len(data), 2)
        return pairs * 11 + rest * 6
    return len(data.encode("utf-8")) * 8


def count_bits(mode: str, version: int) -> int:
    """Width of the character count indicator for this mode and version."""
    widths = COUNT_BITS[mode]
    if version <= 9:
        return widths[0]
    if version <= 26:
        return widths[1]
    return widths[2]


def choose_version(mode: str, data: str, ecc: str) -> int:
    """The smallest version that holds this payload at this error correction level."""
    needed = payload_bits(mode, data)
    for version in range(1, 41):
        available = data_codewords(version, ecc) * 8
        if 4 + count_bits(mode, version) + needed <= available:
            return version
    raise CapacityError(
        "data is too long: {0} bytes do not fit in any QR version at level {1} "
        "(the largest, version 40-L, holds 2953 bytes)".format(len(data.encode("utf-8")), ecc)
    )


# --------------------------------------------------------------------------
# Bit stream and codewords
# --------------------------------------------------------------------------


def encode_payload(mode: str, data: str) -> list:
    """The payload as a list of bits, most significant first."""
    bits = []

    def push(value: int, width: int):
        for i in range(width - 1, -1, -1):
            bits.append((value >> i) & 1)

    if mode == "numeric":
        for start in range(0, len(data), 3):
            chunk = data[start:start + 3]
            push(int(chunk), (0, 4, 7, 10)[len(chunk)])
    elif mode == "alnum":
        for start in range(0, len(data), 2):
            chunk = data[start:start + 2]
            if len(chunk) == 2:
                push(ALNUM_CHARS.index(chunk[0]) * 45 + ALNUM_CHARS.index(chunk[1]), 11)
            else:
                push(ALNUM_CHARS.index(chunk[0]), 6)
    else:
        for byte in data.encode("utf-8"):
            push(byte, 8)
    return bits


def build_codewords(mode: str, data: str, version: int, ecc: str) -> list:
    """The full data codeword sequence: header, payload, terminator and padding."""
    bits = []
    header = MODES[mode]
    for i in range(3, -1, -1):
        bits.append((header >> i) & 1)
    width = count_bits(mode, version)
    length = len(data.encode("utf-8")) if mode == "byte" else len(data)
    if length >= (1 << width):
        raise CapacityError("payload length {0} does not fit the {1}-bit count field".format(
            length, width))
    for i in range(width - 1, -1, -1):
        bits.append((length >> i) & 1)
    bits.extend(encode_payload(mode, data))

    capacity = data_codewords(version, ecc) * 8
    if len(bits) > capacity:
        raise CapacityError("payload does not fit version {0} at level {1}".format(version, ecc))
    bits.extend([0] * min(4, capacity - len(bits)))
    bits.extend([0] * (-len(bits) % 8))

    codewords = [int("".join(str(bit) for bit in bits[i:i + 8]), 2)
                 for i in range(0, len(bits), 8)]
    pad = (0xEC, 0x11)
    index = 0
    while len(codewords) < data_codewords(version, ecc):
        codewords.append(pad[index % 2])
        index += 1
    return codewords


def interleave(codewords, version: int, ecc: str) -> list:
    """Split into blocks, add error correction, and interleave per the standard."""
    ec_per_block, groups = VERSION_TABLE[version][ECC_LEVELS.index(ecc)]
    divisor = rs_divisor(ec_per_block)

    blocks = []
    offset = 0
    for count, size in groups:
        for _ in range(count):
            blocks.append(codewords[offset:offset + size])
            offset += size
    if offset != len(codewords):
        raise QrError("internal error: block sizes do not add up")

    result = []
    for i in range(max(len(block) for block in blocks)):
        for block in blocks:
            if i < len(block):
                result.append(block[i])
    ec_blocks = [rs_remainder(block, divisor) for block in blocks]
    for i in range(ec_per_block):
        for block in ec_blocks:
            result.append(block[i])
    return result


# --------------------------------------------------------------------------
# The module matrix
# --------------------------------------------------------------------------


class Matrix:
    """A square QR matrix plus the map of which modules are function patterns."""

    def __init__(self, version: int):
        self.version = version
        self.size = version * 4 + 17
        self.modules = [[False] * self.size for _ in range(self.size)]
        self.function = [[False] * self.size for _ in range(self.size)]

    def set_function(self, x: int, y: int, dark: bool) -> None:
        """Set a module that belongs to a function pattern, not to the data."""
        if 0 <= x < self.size and 0 <= y < self.size:
            self.modules[y][x] = bool(dark)
            self.function[y][x] = True

    def draw_function_patterns(self) -> None:
        """Timing patterns, finder patterns, alignment patterns and reserved areas."""
        for i in range(self.size):
            self.set_function(6, i, i % 2 == 0)
            self.set_function(i, 6, i % 2 == 0)

        for x, y in ((3, 3), (self.size - 4, 3), (3, self.size - 4)):
            for dy in range(-4, 5):
                for dx in range(-4, 5):
                    distance = max(abs(dx), abs(dy))
                    self.set_function(x + dx, y + dy, distance not in (2, 4))

        positions = alignment_positions(self.version)
        last = len(positions) - 1
        for i, x in enumerate(positions):
            for j, y in enumerate(positions):
                if (i, j) in ((0, 0), (0, last), (last, 0)):
                    continue  # these three would sit on a finder pattern
                for dy in range(-2, 3):
                    for dx in range(-2, 3):
                        self.set_function(x + dx, y + dy, max(abs(dx), abs(dy)) != 1)

        # Reserve the format areas with a dummy value; the real bits come later.
        self.draw_format_bits("M", 0)
        self.draw_version_bits()

    def draw_format_bits(self, ecc: str, mask: int) -> None:
        """Both copies of the 15-bit format information."""
        data = ECC_FORMAT_BITS[ecc] << 3 | mask
        remainder = data
        for _ in range(10):
            remainder = (remainder << 1) ^ ((remainder >> 9) * 0x537)
        bits = (data << 10 | remainder) ^ 0x5412

        def bit(index: int) -> bool:
            return ((bits >> index) & 1) != 0

        for i in range(6):
            self.set_function(8, i, bit(i))
        self.set_function(8, 7, bit(6))
        self.set_function(8, 8, bit(7))
        self.set_function(7, 8, bit(8))
        for i in range(9, 15):
            self.set_function(14 - i, 8, bit(i))

        for i in range(8):
            self.set_function(self.size - 1 - i, 8, bit(i))
        for i in range(8, 15):
            self.set_function(8, self.size - 15 + i, bit(i))
        self.set_function(8, self.size - 8, True)  # the always-dark module

    def draw_version_bits(self) -> None:
        """The 18-bit version information, versions 7 and up."""
        if self.version < 7:
            return
        remainder = self.version
        for _ in range(12):
            remainder = (remainder << 1) ^ ((remainder >> 11) * 0x1F25)
        bits = self.version << 12 | remainder
        for i in range(18):
            dark = ((bits >> i) & 1) != 0
            a = self.size - 11 + i % 3
            b = i // 3
            self.set_function(a, b, dark)
            self.set_function(b, a, dark)

    def draw_codewords(self, codewords) -> None:
        """Place the bit stream in the two-column zigzag the standard prescribes."""
        bits = []
        for codeword in codewords:
            for i in range(7, -1, -1):
                bits.append((codeword >> i) & 1)
        index = 0
        right = self.size - 1
        while right >= 1:
            if right == 6:
                right = 5  # column 6 is the vertical timing pattern
            for vertical in range(self.size):
                for column in range(2):
                    x = right - column
                    upward = ((right + 1) & 2) == 0
                    y = self.size - 1 - vertical if upward else vertical
                    if not self.function[y][x] and index < len(bits):
                        self.modules[y][x] = bits[index] != 0
                        index += 1
            right -= 2

    def apply_mask(self, mask: int) -> None:
        """Flip the data modules the mask selects. Function patterns stay put."""
        for y in range(self.size):
            for x in range(self.size):
                if self.function[y][x]:
                    continue
                if mask_condition(mask, x, y):
                    self.modules[y][x] = not self.modules[y][x]

    def penalty(self) -> int:
        """The standard's four penalty rules, added up. Lower is better."""
        score = 0
        size = self.size
        rows = self.modules
        columns = [[rows[y][x] for y in range(size)] for x in range(size)]

        for lines in (rows, columns):
            for line in lines:
                run_value = line[0]
                run_length = 1
                for value in line[1:]:
                    if value == run_value:
                        run_length += 1
                    else:
                        if run_length >= 5:
                            score += 3 + run_length - 5
                        run_value = value
                        run_length = 1
                if run_length >= 5:
                    score += 3 + run_length - 5

        for y in range(size - 1):
            for x in range(size - 1):
                value = rows[y][x]
                if value == rows[y][x + 1] == rows[y + 1][x] == rows[y + 1][x + 1]:
                    score += 3

        finder_like = (
            (True, False, True, True, True, False, True, False, False, False, False),
            (False, False, False, False, True, False, True, True, True, False, True),
        )
        for lines in (rows, columns):
            for line in lines:
                for start in range(size - 10):
                    window = tuple(line[start:start + 11])
                    if window in finder_like:
                        score += 40

        dark = sum(1 for row in rows for value in row if value)
        total = size * size
        percent = dark * 100 // total
        score += 10 * min(abs(percent - 50) // 5, 9)
        return score


def mask_condition(mask: int, x: int, y: int) -> bool:
    """Whether the given mask flips the module at column x, row y."""
    if mask == 0:
        return (x + y) % 2 == 0
    if mask == 1:
        return y % 2 == 0
    if mask == 2:
        return x % 3 == 0
    if mask == 3:
        return (x + y) % 3 == 0
    if mask == 4:
        return (x // 3 + y // 2) % 2 == 0
    if mask == 5:
        return x * y % 2 + x * y % 3 == 0
    if mask == 6:
        return (x * y % 2 + x * y % 3) % 2 == 0
    if mask == 7:
        return ((x + y) % 2 + x * y % 3) % 2 == 0
    raise QrError("mask must be 0-7, got {0}".format(mask))


def build(data: str, ecc: str = "M", mode: str = "auto", mask=None):
    """Build the matrix for some text. Returns (matrix, mode, version, mask)."""
    if ecc not in ECC_LEVELS:
        raise QrError("error correction must be one of {0}, got {1!r}".format(
            ", ".join(ECC_LEVELS), ecc))
    if not data:
        raise QrError("nothing to encode: the input is empty")
    if mode == "auto":
        mode = pick_mode(data)
    if mode not in MODES:
        raise QrError("mode must be auto, numeric, alnum or byte, got {0!r}".format(mode))
    if mode == "numeric" and not (data.isdigit() and data.isascii()):
        raise QrError("numeric mode needs digits only")
    if mode == "alnum" and not all(char in ALNUM_CHARS for char in data):
        raise QrError("alphanumeric mode needs the QR alphanumeric character set")

    version = choose_version(mode, data, ecc)
    codewords = interleave(build_codewords(mode, data, version, ecc), version, ecc)

    matrix = Matrix(version)
    matrix.draw_function_patterns()
    matrix.draw_codewords(codewords)

    if mask is None:
        best_mask, best_score = 0, None
        for candidate in range(8):
            trial = Matrix(version)
            trial.modules = [row[:] for row in matrix.modules]
            trial.function = matrix.function
            trial.apply_mask(candidate)
            trial.draw_format_bits(ecc, candidate)
            score = trial.penalty()
            if best_score is None or score < best_score:
                best_mask, best_score = candidate, score
        mask = best_mask
    elif not isinstance(mask, int) or not 0 <= mask <= 7:
        raise QrError("mask must be 0-7, got {0!r}".format(mask))

    matrix.apply_mask(mask)
    matrix.draw_format_bits(ecc, mask)
    return matrix, mode, version, mask


# --------------------------------------------------------------------------
# Rendering
# --------------------------------------------------------------------------


def render_blocks(matrix, border: int = 4, ascii_only: bool = False) -> str:
    """The matrix as text: Unicode half blocks, or two characters per module."""
    size = matrix.size
    grid = [[False] * (size + 2 * border) for _ in range(size + 2 * border)]
    for y in range(size):
        for x in range(size):
            grid[y + border][x + border] = matrix.modules[y][x]

    width = len(grid)
    lines = []
    if ascii_only:
        for row in grid:
            lines.append("".join("##" if value else "  " for value in row))
        return "\n".join(lines)

    for y in range(0, width, 2):
        top = grid[y]
        bottom = grid[y + 1] if y + 1 < width else [False] * width
        line = []
        for x in range(width):
            pair = (top[x], bottom[x])
            line.append("\u2588" if pair == (True, True) else
                        "\u2580" if pair == (True, False) else
                        "\u2584" if pair == (False, True) else " ")
        lines.append("".join(line))
    return "\n".join(lines)


def _png_chunk(kind: bytes, payload: bytes) -> bytes:
    """One PNG chunk: length, type, payload, CRC."""
    return (struct.pack(">I", len(payload)) + kind + payload
            + struct.pack(">I", zlib.crc32(kind + payload) & 0xFFFFFFFF))


def png_bytes(matrix, scale: int = 8, border: int = 4) -> bytes:
    """An 8-bit greyscale PNG of the matrix, with a quiet zone."""
    modules = matrix.size + 2 * border
    width = modules * scale
    rows = []
    for y in range(modules):
        module_y = y - border
        line = bytearray()
        for x in range(modules):
            module_x = x - border
            dark = (0 <= module_y < matrix.size and 0 <= module_x < matrix.size
                    and matrix.modules[module_y][module_x])
            line.extend((0 if dark else 255).to_bytes(1, "big") * scale)
        scanline = b"\x00" + bytes(line)
        rows.append(scanline * scale)

    header = struct.pack(">IIBBBBB", width, width, 8, 0, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n"
            + _png_chunk(b"IHDR", header)
            + _png_chunk(b"IDAT", zlib.compress(b"".join(rows), 9))
            + _png_chunk(b"IEND", b""))


def describe(matrix, mode: str, version: int, ecc: str, mask: int) -> dict:
    """The facts about a generated code, as a dict for --json and the summary line."""
    return {
        "version": version,
        "ecc": ecc,
        "mask": mask,
        "mode": mode,
        "modules": matrix.size,
        "data_codewords": data_codewords(version, ecc),
        "ecc_codewords": total_codewords(version, ecc) - data_codewords(version, ecc),
    }


def summary(info: dict, width_px=None) -> str:
    """One line describing what was produced."""
    parts = [
        "version {0}".format(info["version"]),
        "level {0}".format(info["ecc"]),
        "mask {0}".format(info["mask"]),
        "{0} mode".format(info["mode"]),
        "{0}x{0} modules".format(info["modules"]),
    ]
    if width_px:
        parts.append("{0}x{0} px".format(width_px))
    return ", ".join(parts)


# --------------------------------------------------------------------------
# Command line
# --------------------------------------------------------------------------

MAX_SCALE = 64
MAX_BORDER = 16
MAX_PIXELS = 4096
MAX_INPUT_BYTES = 65536


def read_input(data_args, filename) -> str:
    """The text to encode: the argument, a file, or stdin when it is '-'."""
    if filename and data_args:
        raise QrError("give the text as an argument or with --file, not both")
    if filename:
        if filename == "-":
            raw = sys.stdin.buffer.read(MAX_INPUT_BYTES + 1)
        else:
            with open(filename, "rb") as handle:
                raw = handle.read(MAX_INPUT_BYTES + 1)
        if len(raw) > MAX_INPUT_BYTES:
            raise QrError("input is larger than {0} bytes".format(MAX_INPUT_BYTES))
        try:
            return raw.decode("utf-8").rstrip("\r\n")
        except UnicodeDecodeError:
            raise QrError("{0} is not valid UTF-8 text".format(filename))
    if not data_args:
        raise QrError("give me some text to encode, or use --file")
    if len(data_args) > 1:
        raise QrError(
            "got {0} separate arguments; quote the text so it stays one string, "
            "or use --file".format(len(data_args)))
    return data_args[0]


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="qrgen",
        description="Generate a QR code as a PNG file or as terminal blocks.",
    )
    parser.add_argument("data", nargs="*", help="the text to encode")
    parser.add_argument("-f", "--file", help="read the text from a file ('-' for stdin)")
    parser.add_argument("-o", "--output", help="write a PNG here instead of printing blocks")
    parser.add_argument("-e", "--ecc", default="M", choices=list(ECC_LEVELS),
                        help="error correction level (default: M, about 15% recoverable)")
    parser.add_argument("-s", "--scale", type=int, default=8,
                        help="pixels per module in the PNG (default: 8)")
    parser.add_argument("-b", "--border", type=int, default=4,
                        help="quiet zone in modules (default: 4, the standard minimum)")
    parser.add_argument("--mode", default="auto", choices=["auto", "numeric", "alnum", "byte"],
                        help="encoding mode (default: auto, the most compact that fits)")
    parser.add_argument("--mask", type=int, default=None,
                        help="force a mask 0-7 instead of choosing the best one")
    parser.add_argument("--terminal", action="store_true",
                        help="also print the code as blocks when writing a PNG")
    parser.add_argument("--ascii", action="store_true",
                        help="draw with '##' instead of Unicode half blocks")
    parser.add_argument("--json", action="store_true", help="print a JSON summary")
    parser.add_argument("--quiet", action="store_true", help="no summary line")
    parser.add_argument("--version", action="version", version="qrgen 0.1.0")
    args = parser.parse_args(argv)

    try:
        if not 1 <= args.scale <= MAX_SCALE:
            raise QrError("--scale must be between 1 and {0}".format(MAX_SCALE))
        if not 0 <= args.border <= MAX_BORDER:
            raise QrError("--border must be between 0 and {0}".format(MAX_BORDER))
        text = read_input(args.data, args.file)
        matrix, mode, version, mask = build(text, args.ecc, args.mode, args.mask)
        info = describe(matrix, mode, version, args.ecc, mask)

        width_px = (matrix.size + 2 * args.border) * args.scale
        if width_px > MAX_PIXELS:
            raise QrError(
                "that would be a {0}x{0} pixel image; the limit is {1}. Lower --scale or "
                "--border.".format(width_px, MAX_PIXELS))

        png_written = None
        if args.output:
            payload = png_bytes(matrix, args.scale, args.border)
            with open(args.output, "wb") as handle:
                handle.write(payload)
            png_written = args.output
            info["png"] = png_written
            info["bytes"] = len(payload)

        show_blocks = args.terminal or not args.output
        if show_blocks and not args.json:
            print(render_blocks(matrix, args.border, args.ascii))

        if args.json:
            print(json.dumps(info, indent=2))
        elif not args.quiet:
            line = summary(info, width_px if png_written else None)
            if png_written:
                line = "{0}: {1}".format(png_written, line)
                print(line)
            elif not args.json:
                print(line, file=sys.stderr)
        return 0
    except CapacityError as exc:
        print("qrgen: {0}".format(exc), file=sys.stderr)
        return 1
    except QrError as exc:
        print("qrgen: {0}".format(exc), file=sys.stderr)
        return 2
    except OSError as exc:
        print("qrgen: {0}".format(exc), file=sys.stderr)
        return 2


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())

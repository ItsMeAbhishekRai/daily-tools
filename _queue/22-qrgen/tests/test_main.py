"""Tests for qrgen: the capacity table, the arithmetic, the matrix and the CLI.

No third-party package is needed. The three golden matrices at the bottom were
produced by an independent QR implementation (the ``qrcode`` package, byte for
byte) so the encoder is checked against something other than itself.
"""
import io
import json
import zlib
from types import SimpleNamespace

import pytest

import qrgen_main as cli


# --------------------------------------------------------------------------
# Capacity table
# --------------------------------------------------------------------------


def test_every_version_total_matches_the_raw_module_count():
    """A wrong table row shows up as a codeword count that cannot fill the matrix."""
    for version in range(1, 41):
        expected = cli.raw_data_modules(version) // 8
        for ecc in cli.ECC_LEVELS:
            assert cli.total_codewords(version, ecc) == expected, (version, ecc)


def test_data_codewords_are_monotonic_in_version():
    for ecc in cli.ECC_LEVELS:
        values = [cli.data_codewords(version, ecc) for version in range(1, 41)]
        assert values == sorted(values)
        assert all(a < b for a, b in zip(values, values[1:]))


def test_known_capacities():
    assert cli.data_codewords(1, "L") == 19
    assert cli.data_codewords(1, "M") == 16
    assert cli.data_codewords(1, "H") == 9
    assert cli.data_codewords(40, "L") == 2956
    assert cli.data_codewords(40, "H") == 1276
    # 2956 data codewords minus the 4-bit mode and 16-bit count leaves 2953 bytes.
    assert (2956 * 8 - 20) // 8 == 2953


def test_remainder_bits_are_under_eight():
    for version in range(1, 41):
        assert 0 <= cli.raw_data_modules(version) % 8 < 8


# --------------------------------------------------------------------------
# Arithmetic
# --------------------------------------------------------------------------


def test_gf_multiplication_basics():
    assert cli.gf_mul(0, 123) == 0
    assert cli.gf_mul(1, 123) == 123
    assert cli.gf_mul(2, 128) == 0x1D  # the reduction polynomial in action
    for a in (1, 2, 3, 29, 111, 255):
        for b in (1, 7, 64, 200, 255):
            assert cli.gf_mul(a, b) == cli.gf_mul(b, a)


def test_rs_divisor_has_the_requested_degree():
    for degree in (7, 10, 13, 17, 30):
        divisor = cli.rs_divisor(degree)
        assert len(divisor) == degree
        assert all(0 <= coefficient <= 255 for coefficient in divisor)
    assert cli.rs_divisor(0) == []


@pytest.mark.parametrize("degree", [7, 10, 17, 30])
def test_rs_remainder_makes_every_syndrome_zero(degree):
    """A correct codeword evaluates to zero at all `degree` roots of the generator."""
    data = [(i * 37 + 11) % 256 for i in range(40)]
    remainder = cli.rs_remainder(data, cli.rs_divisor(degree))
    codeword = data + remainder
    for power in range(degree):
        root = 1
        for _ in range(power):
            root = cli.gf_mul(root, 2)
        total = 0
        for coefficient in codeword:
            total = cli.gf_mul(total, root) ^ coefficient
        assert total == 0, (degree, power)


def test_alignment_positions_match_the_standard():
    assert cli.alignment_positions(1) == []
    assert cli.alignment_positions(2) == [6, 18]
    assert cli.alignment_positions(7) == [6, 22, 38]
    assert cli.alignment_positions(14) == [6, 26, 46, 66]
    assert cli.alignment_positions(32) == [6, 34, 60, 86, 112, 138]
    assert cli.alignment_positions(40) == [6, 30, 58, 86, 114, 142, 170]
    for version in range(2, 41):
        positions = cli.alignment_positions(version)
        assert positions[0] == 6
        assert positions[-1] == version * 4 + 10
        assert positions == sorted(positions)


# --------------------------------------------------------------------------
# Mode and version selection
# --------------------------------------------------------------------------


def test_pick_mode():
    assert cli.pick_mode("12345") == "numeric"
    assert cli.pick_mode("HELLO WORLD") == "alnum"
    assert cli.pick_mode("https://example.com/a") == "byte"
    assert cli.pick_mode("caf\u00e9") == "byte"
    assert cli.pick_mode("") == "byte"


def test_payload_bits():
    assert cli.payload_bits("numeric", "1") == 4
    assert cli.payload_bits("numeric", "12") == 7
    assert cli.payload_bits("numeric", "123") == 10
    assert cli.payload_bits("numeric", "1234") == 14
    assert cli.payload_bits("alnum", "A") == 6
    assert cli.payload_bits("alnum", "AB") == 11
    assert cli.payload_bits("byte", "abc") == 24
    assert cli.payload_bits("byte", "\u00e9") == 16  # two UTF-8 bytes


def test_count_bits_widen_at_the_version_boundaries():
    assert cli.count_bits("byte", 9) == 8
    assert cli.count_bits("byte", 10) == 16
    assert cli.count_bits("numeric", 9) == 10
    assert cli.count_bits("numeric", 10) == 12
    assert cli.count_bits("numeric", 27) == 14
    assert cli.count_bits("alnum", 26) == 11
    assert cli.count_bits("alnum", 27) == 13


def test_choose_version_picks_the_smallest_that_fits():
    assert cli.choose_version("alnum", "HELLO WORLD", "M") == 1
    assert cli.choose_version("byte", "x" * 20, "M") == 2
    assert cli.choose_version("byte", "x" * 200, "L") < cli.choose_version("byte", "x" * 200, "H")


def test_choose_version_refuses_data_that_cannot_fit():
    with pytest.raises(cli.CapacityError):
        cli.choose_version("byte", "x" * 2954, "L")
    with pytest.raises(cli.CapacityError):
        cli.choose_version("byte", "x" * 1274, "H")


def test_every_table_row_can_be_filled_and_interleaved():
    """Every version and level must produce exactly its total codeword count."""
    for version in range(1, 41):
        for ecc in cli.ECC_LEVELS:
            codewords = cli.build_codewords("byte", "x", version, ecc)
            assert len(codewords) == cli.data_codewords(version, ecc)
            blocks = cli.interleave(codewords, version, ecc)
            assert len(blocks) == cli.total_codewords(version, ecc)
            assert all(0 <= value <= 255 for value in blocks)


def test_interleave_rejects_a_short_codeword_list():
    with pytest.raises(cli.QrError):
        cli.interleave([1, 2, 3], 1, "M")


# --------------------------------------------------------------------------
# The matrix
# --------------------------------------------------------------------------


def finder_expected(x, y):
    """The 7x7 finder pattern in local coordinates: every ring is dark but the middle one."""
    return max(abs(x - 3), abs(y - 3)) != 2


def test_size_and_finder_patterns():
    matrix, _mode, version, _mask = cli.build("HELLO WORLD", "M")
    assert matrix.size == version * 4 + 17
    for origin_x, origin_y in ((0, 0), (matrix.size - 7, 0), (0, matrix.size - 7)):
        for y in range(7):
            for x in range(7):
                assert matrix.modules[origin_y + y][origin_x + x] == finder_expected(x, y)


def test_separators_are_light():
    matrix, _mode, _version, _mask = cli.build("HELLO WORLD", "M")
    size = matrix.size
    for i in range(8):
        assert matrix.modules[7][i] is False
        assert matrix.modules[i][7] is False
        assert matrix.modules[size - 8][i] is False
        assert matrix.modules[i][size - 8] is False


def test_timing_pattern_alternates():
    matrix, _mode, _version, _mask = cli.build("HELLO WORLD", "M")  # version 1: no alignment
    for i in range(8, matrix.size - 8):
        assert matrix.modules[6][i] == (i % 2 == 0)
        assert matrix.modules[i][6] == (i % 2 == 0)


def test_the_dark_module_is_always_dark():
    for text, ecc in (("HELLO WORLD", "M"), ("x" * 300, "L")):
        matrix, _mode, _version, _mask = cli.build(text, ecc)
        assert matrix.modules[matrix.size - 8][8] is True


def decode_format_copy_one(matrix):
    bits = [matrix.modules[i][8] for i in range(6)]
    bits.append(matrix.modules[7][8])
    bits.append(matrix.modules[8][8])
    bits.append(matrix.modules[8][7])
    bits.extend(matrix.modules[8][14 - i] for i in range(9, 15))
    return sum(int(bit) << index for index, bit in enumerate(bits))


def decode_format_copy_two(matrix):
    size = matrix.size
    bits = [matrix.modules[8][size - 1 - i] for i in range(8)]
    bits.extend(matrix.modules[size - 15 + i][8] for i in range(8, 15))
    return sum(int(bit) << index for index, bit in enumerate(bits))


@pytest.mark.parametrize("ecc", list(cli.ECC_LEVELS))
def test_format_information_is_valid_and_consistent(ecc):
    """Both copies must carry the same 15 bits, with a correct BCH check."""
    matrix, _mode, _version, mask = cli.build("HELLO WORLD", ecc)
    first = decode_format_copy_one(matrix)
    second = decode_format_copy_two(matrix)
    assert first == second

    value = first ^ 0x5412
    data = value >> 10
    assert data >> 3 == cli.ECC_FORMAT_BITS[ecc]
    assert data & 0b111 == mask

    remainder = data
    for _ in range(10):
        remainder = (remainder << 1) ^ ((remainder >> 9) * 0x537)
    assert value & 0x3FF == remainder


def test_version_information_appears_from_version_seven():
    _small, _mode, version, _mask = cli.build("HELLO WORLD", "M")
    assert version < 7

    large, _mode, version, _mask = cli.build("x" * 200, "M")
    assert version >= 7
    bits = 0
    for i in range(18):
        a = large.size - 11 + i % 3
        b = i // 3
        assert large.modules[b][a] == large.modules[a][b]
        bits |= int(large.modules[b][a]) << i
    assert bits >> 12 == version
    remainder = version
    for _ in range(12):
        remainder = (remainder << 1) ^ ((remainder >> 11) * 0x1F25)
    assert bits & 0xFFF == remainder


def test_the_chosen_mask_has_the_lowest_penalty():
    text, ecc = "https://example.com/some/page", "Q"
    _matrix, _mode, _version, chosen = cli.build(text, ecc)
    scores = []
    for mask in range(8):
        candidate, _m, _v, _k = cli.build(text, ecc, mask=mask)
        scores.append(candidate.penalty())
    assert scores[chosen] == min(scores)


def test_mask_condition_table():
    expected = {
        0: lambda x, y: (x + y) % 2 == 0,
        1: lambda x, y: y % 2 == 0,
        2: lambda x, y: x % 3 == 0,
        3: lambda x, y: (x + y) % 3 == 0,
        4: lambda x, y: (x // 3 + y // 2) % 2 == 0,
        5: lambda x, y: x * y % 2 + x * y % 3 == 0,
        6: lambda x, y: (x * y % 2 + x * y % 3) % 2 == 0,
        7: lambda x, y: ((x + y) % 2 + x * y % 3) % 2 == 0,
    }
    for mask, rule in expected.items():
        for x in range(12):
            for y in range(12):
                assert cli.mask_condition(mask, x, y) == rule(x, y), (mask, x, y)
    with pytest.raises(cli.QrError):
        cli.mask_condition(8, 0, 0)


def test_build_rejects_impossible_requests():
    with pytest.raises(cli.QrError):
        cli.build("")
    with pytest.raises(cli.QrError):
        cli.build("HELLO", "Z")
    with pytest.raises(cli.QrError):
        cli.build("hello", "M", mode="numeric")
    with pytest.raises(cli.QrError):
        cli.build("hello!", "M", mode="alnum")
    with pytest.raises(cli.QrError):
        cli.build("hello", "M", mask=9)
    with pytest.raises(cli.CapacityError):
        cli.build("x" * 3000, "H")


def test_utf8_text_is_counted_in_bytes():
    matrix, mode, version, _mask = cli.build("\u00e9\u00e9\u00e9", "M")
    assert mode == "byte"
    assert cli.payload_bits("byte", "\u00e9\u00e9\u00e9") == 48
    assert matrix.size == version * 4 + 17


# --------------------------------------------------------------------------
# Rendering
# --------------------------------------------------------------------------


def test_ascii_blocks_have_the_quiet_zone():
    matrix, _mode, _version, _mask = cli.build("HELLO WORLD", "M")
    text = cli.render_blocks(matrix, border=4, ascii_only=True)
    lines = text.split("\n")
    assert len(lines) == matrix.size + 8
    assert all(line == " " * ((matrix.size + 8) * 2) for line in lines[:4])
    assert all(line == " " * ((matrix.size + 8) * 2) for line in lines[-4:])
    body = lines[4]
    assert body.startswith(" " * 8)
    assert set(text) - {"\n"} <= {" ", "#"}


def test_unicode_blocks_halve_the_rows():
    matrix, _mode, _version, _mask = cli.build("HELLO WORLD", "M")
    text = cli.render_blocks(matrix, border=4)
    lines = text.split("\n")
    assert len(lines) == (matrix.size + 8 + 1) // 2
    assert set(text) - {"\n"} <= {" ", "\u2580", "\u2584", "\u2588"}


def test_zero_border_is_allowed():
    matrix, _mode, _version, _mask = cli.build("HI", "L")
    lines = cli.render_blocks(matrix, border=0, ascii_only=True).split("\n")
    assert len(lines) == matrix.size
    assert lines[0].startswith("######")


def test_png_header_and_pixels():
    matrix, _mode, _version, _mask = cli.build("HELLO WORLD", "M")
    payload = cli.png_bytes(matrix, scale=3, border=2)
    assert payload.startswith(b"\x89PNG\r\n\x1a\n")
    assert payload[12:16] == b"IHDR"

    modules = matrix.size + 4
    width = modules * 3
    start = payload.index(b"IDAT")
    length = int.from_bytes(payload[start - 4:start], "big")
    raw = zlib.decompress(payload[start + 4:start + 4 + length])
    assert len(raw) == width * (1 + width)
    assert raw[0] == 0  # filter type 0 on every scanline

    def pixel(x, y):
        offset = y * (width + 1) + 1 + x
        return raw[offset]

    assert pixel(0, 0) == 255  # quiet zone is white
    # the top-left finder pattern starts after the 2-module border
    assert pixel(2 * 3, 2 * 3) == 0
    assert pixel(2 * 3 + 3, 2 * 3) == 0
    assert pixel(2 * 3, 2 * 3 + 3) == 0


def test_png_is_deterministic():
    matrix, _mode, _version, _mask = cli.build("HELLO WORLD", "M")
    assert cli.png_bytes(matrix, 2, 4) == cli.png_bytes(matrix, 2, 4)


def test_describe_and_summary():
    matrix, mode, version, mask = cli.build("HELLO WORLD", "M")
    info = cli.describe(matrix, mode, version, "M", mask)
    assert info["version"] == version
    assert info["mode"] == "alnum"
    assert info["modules"] == matrix.size
    assert info["data_codewords"] + info["ecc_codewords"] == cli.total_codewords(version, "M")
    line = cli.summary(info)
    assert "version" in line and "level M" in line and "mask" in line


# --------------------------------------------------------------------------
# Input handling and the command line
# --------------------------------------------------------------------------


def test_read_input_from_a_file_strips_the_newline(tmp_path):
    path = tmp_path / "note.txt"
    path.write_text("https://example.com\n", encoding="utf-8")
    assert cli.read_input([], str(path)) == "https://example.com"


def test_read_input_from_stdin(monkeypatch):
    monkeypatch.setattr(cli.sys, "stdin", SimpleNamespace(buffer=io.BytesIO(b"hello\n")))
    assert cli.read_input([], "-") == "hello"


def test_read_input_rejects_binary_and_mixed_sources(tmp_path):
    path = tmp_path / "blob.bin"
    path.write_bytes(b"\xff\xfe\x00binary")
    with pytest.raises(cli.QrError):
        cli.read_input([], str(path))
    with pytest.raises(cli.QrError):
        cli.read_input(["text"], str(path))
    with pytest.raises(cli.QrError):
        cli.read_input([], None)
    with pytest.raises(cli.QrError):
        cli.read_input(["two", "words"], None)


def test_read_input_caps_the_file_size(tmp_path):
    path = tmp_path / "big.txt"
    path.write_bytes(b"a" * (cli.MAX_INPUT_BYTES + 1))
    with pytest.raises(cli.QrError):
        cli.read_input([], str(path))


def test_main_prints_blocks_and_a_summary(capsys):
    assert cli.main(["HELLO WORLD"]) == 0
    captured = capsys.readouterr()
    assert "\u2588" in captured.out or "\u2580" in captured.out
    assert "version 1" in captured.err


def test_main_writes_a_png_and_json(tmp_path, capsys):
    target = tmp_path / "code.png"
    assert cli.main(["https://example.com", "-o", str(target), "--json", "--quiet"]) == 0
    info = json.loads(capsys.readouterr().out)
    assert info["mode"] == "byte"
    assert info["ecc"] == "M"
    assert info["png"] == str(target)
    assert target.read_bytes().startswith(b"\x89PNG")
    assert info["bytes"] == target.stat().st_size


def test_main_reports_capacity_and_argument_errors(capsys):
    assert cli.main(["x" * 3000, "-e", "H"]) == 1
    assert "too long" in capsys.readouterr().err

    assert cli.main([]) == 2
    assert cli.main([""]) == 2
    assert cli.main(["HI", "-s", "0"]) == 2
    assert cli.main(["HI", "-b", "99"]) == 2
    assert cli.main(["HI", "--mode", "numeric"]) == 2
    assert cli.main(["HI", "-f", "/nonexistent/file"]) == 2


def test_main_refuses_an_image_that_is_too_large(capsys):
    assert cli.main(["x" * 2000, "-e", "L", "-s", "64"]) == 2
    assert "limit" in capsys.readouterr().err


def test_main_terminal_and_png_together(tmp_path, capsys):
    target = tmp_path / "both.png"
    assert cli.main(["HI", "-o", str(target), "--terminal", "--ascii"]) == 0
    captured = capsys.readouterr()
    assert "##" in captured.out
    assert target.exists()


# --------------------------------------------------------------------------
# Goldens: the same matrices an independent implementation produces
# --------------------------------------------------------------------------

GOLDEN_CASES = [
    ("HELLO WORLD", "M", 1, [
        "111111100010101111111",
        "100000101110001000001",
        "101110100010101011101",
        "101110100010101011101",
        "101110101011101011101",
        "100000100111001000001",
        "111111101010101111111",
        "000000000000000000000",
        "101010100100100010010",
        "011110001001000010001",
        "000111111101001011000",
        "111101011001110101110",
        "010011110101001110101",
        "000000001010001000101",
        "111111100000100101100",
        "100000100110001101000",
        "101110101100101111111",
        "101110100011010100010",
        "101110101111011101001",
        "100000100001110001011",
        "111111101101011100001",
    ]),
    ("1234567890", "L", 1, [
        "111111100101101111111",
        "100000100111001000001",
        "101110101101101011101",
        "101110100101001011101",
        "101110100010101011101",
        "100000100000101000001",
        "111111101010101111111",
        "000000001101100000000",
        "111011111111011000100",
        "001111000010001000001",
        "100110100100100011000",
        "101010001000001001001",
        "001100110010101010011",
        "000000001011010101010",
        "111111101101011101000",
        "100000101101110111011",
        "101110101011011101101",
        "101110100010001100010",
        "101110101110100011101",
        "100000101100001101000",
        "111111101010101010101",
    ]),
    ("https://github.com/ItsMeAbhishekRai/daily-tools", "M", 4, [
        "111111100111000010011001001111111",
        "100000100001100110100010001000001",
        "101110101100101000001110001011101",
        "101110101110100100100010101011101",
        "101110101101011110001101001011101",
        "100000101111100001110000001000001",
        "111111101010101010101010101111111",
        "000000001000100010011101000000000",
        "101111100010011010011001001111100",
        "001101010001010011111001001101101",
        "000100100011111111001110101010110",
        "110000000100110101100100110011101",
        "001000111010001010011011110111000",
        "110111011101000101100011001000111",
        "000101100110000110001010111001110",
        "111010001111000100000100011101100",
        "101010110001000101000010110110001",
        "110011001010101010101101001101110",
        "111000100011001100101000111110110",
        "001001000100101100011110000111111",
        "011111101110100000110100010111001",
        "111101000010100110001101011000001",
        "100000100010010000010000010101110",
        "101011011100000010011110011000111",
        "101111100001001000010011111110011",
        "000000001010100011110001100010101",
        "111111100110001101001011101010110",
        "100000101110011001101001100011110",
        "101110101011011110011110111111010",
        "101110101101101100100001110011001",
        "101110101001011110101010001101000",
        "100000100000000100000110001011100",
        "111111101100001101000010110100010",
    ]),
]


@pytest.mark.parametrize("text,ecc,version,rows", GOLDEN_CASES)
def test_golden_matrices(text, ecc, version, rows):
    matrix, _mode, built_version, _mask = cli.build(text, ecc)
    assert built_version == version
    produced = ["".join("1" if value else "0" for value in row) for row in matrix.modules]
    assert produced == rows

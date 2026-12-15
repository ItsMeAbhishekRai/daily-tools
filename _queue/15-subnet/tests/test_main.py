import pytest

import subnet_main as cli


def test_slash_24_basics():
    data = cli.describe("192.168.1.10/24")
    assert data["network"] == "192.168.1.0"
    assert data["broadcast"] == "192.168.1.255"
    assert data["netmask"] == "255.255.255.0"
    assert data["usable_hosts"] == 254
    assert data["total_addresses"] == 256


def test_host_range():
    data = cli.describe("10.0.0.0/30")
    assert data["first_host"] == "10.0.0.1"
    assert data["last_host"] == "10.0.0.2"
    assert data["usable_hosts"] == 2


def test_point_to_point_link():
    data = cli.describe("10.0.0.0/31")
    assert data["usable_hosts"] == 2


def test_private_and_global_flags():
    assert cli.describe("192.168.0.0/16")["is_private"] is True
    assert cli.describe("8.8.8.0/24")["is_private"] is False


def test_wildcard_mask():
    assert cli.describe("192.168.1.0/24")["hostmask"] == "0.0.0.255"


def test_split_into_four():
    parts = cli.split("192.168.1.0/24", 4)
    assert parts == ["192.168.1.0/26", "192.168.1.64/26", "192.168.1.128/26", "192.168.1.192/26"]


def test_split_into_two():
    assert cli.split("10.0.0.0/8", 2) == ["10.0.0.0/9", "10.128.0.0/9"]


def test_split_rejects_zero():
    with pytest.raises(ValueError):
        cli.split("10.0.0.0/8", 0)


def test_bad_input_is_rejected():
    with pytest.raises(ValueError):
        cli.describe("not-an-address")


def test_ipv6_is_supported():
    data = cli.describe("2001:db8::/32")
    assert data["version"] == 6
    assert data["total_addresses"] == 2 ** 96


def test_render_has_the_key_lines():
    text = cli.render(cli.describe("192.168.1.0/24"))
    assert "netmask" in text and "broadcast" in text and "hosts" in text


def test_main_prints_a_table(capsys):
    assert cli.main(["192.168.1.10/24"]) == 0
    assert "255.255.255.0" in capsys.readouterr().out


def test_main_split(capsys):
    assert cli.main(["192.168.1.0/24", "--split", "4"]) == 0
    assert "split into 4" in capsys.readouterr().out


def test_main_rejects_bad_input(capsys):
    assert cli.main(["nope"]) == 2


# --- regression tests for DT-20261215-025 and -026 --------------------------

def test_large_network_does_not_materialise_every_host():
    """A /8 has 16.7M addresses; describing it must stay cheap."""
    data = cli.describe("10.0.0.0/8")
    assert data["first_host"] == "10.0.0.1"
    assert data["last_host"] == "10.255.255.254"
    assert data["total_addresses"] == 16777216


def test_default_route_is_described():
    data = cli.describe("0.0.0.0/0")
    assert data["first_host"] == "0.0.0.1"
    assert data["last_host"] == "255.255.255.254"


def test_split_builds_only_the_requested_count():
    parts = cli.split("10.0.0.0/8", 4)
    assert len(parts) == 4
    assert parts[0] == "10.0.0.0/10"

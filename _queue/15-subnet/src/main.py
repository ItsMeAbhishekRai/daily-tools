"""Compatibility shim.

The real module is ``subnet_main``, which is what gets installed and what gives
this tool a unique import name (DT-20261215-054). ``python src/main.py`` and
``python -m main`` keep working exactly as before.
"""
from __future__ import annotations

import argparse
import ipaddress
import itertools
import sys

from subnet_main import *  # noqa: F401,F403
from subnet_main import main  # noqa: F401

def describe(network) -> dict:
    """Everything worth knowing about one network."""
    net = ipaddress.ip_network(network, strict=False)
    data = {
        "network": str(net.network_address),
        "cidr": str(net),
        "netmask": str(net.netmask),
        "hostmask": str(net.hostmask),
        "broadcast": str(net.broadcast_address) if net.version == 4 else None,
        "version": net.version,
        "prefix": net.prefixlen,
        "total_addresses": net.num_addresses,
        "usable_hosts": max(net.num_addresses - 2, 0) if net.version == 4 and net.prefixlen < 31 else net.num_addresses,
        "is_private": net.is_private,
        "is_global": net.is_global,
    }
    if net.version == 4 and net.num_addresses > 2:
        # DT-20261215-025: list(net.hosts()) materialised every address, so a
        # /8 or 0.0.0.0/0 died with MemoryError. Compute the range instead.
        data["first_host"] = str(net.network_address + 1)
        data["last_host"] = str(net.broadcast_address - 1)
    else:
        data["first_host"] = str(net.network_address)
        data["last_host"] = str(net.broadcast_address) if net.version == 4 else str(net[-1])
    return data


def split(network, count: int) -> list:
    """Divide a network into ``count`` equally sized subnets."""
    net = ipaddress.ip_network(network, strict=False)
    if count < 1:
        raise ValueError("count must be at least 1")
    if count > net.num_addresses:
        raise ValueError("cannot split a /{0} into {1} parts".format(net.prefixlen, count))
    new_prefix = net.prefixlen + (count - 1).bit_length()
    if new_prefix > net.max_prefixlen:
        raise ValueError("not enough address space for {0} subnets".format(count))
    # DT-20261215-026: build only as many subnets as were asked for.
    return [str(subnet) for subnet in itertools.islice(net.subnets(new_prefix=new_prefix), count)]


def render(data: dict) -> str:
    lines = [
        "network    {0}".format(data["cidr"]),
        "netmask    {0}".format(data["netmask"]),
        "wildcard   {0}".format(data["hostmask"]),
    ]
    if data["broadcast"]:
        lines.append("broadcast  {0}".format(data["broadcast"]))
    lines.extend(
        [
            "hosts      {0} usable of {1} addresses".format(data["usable_hosts"], data["total_addresses"]),
            "range      {0} - {1}".format(data["first_host"], data["last_host"]),
            "private    {0}".format("yes" if data["is_private"] else "no"),
        ]
    )
    return "\n".join(lines)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="subnet",
        description="Subnet calculator: mask, broadcast, host range, usable hosts, and subnet splitting.",
    )
    parser.add_argument("network", help="an address or network, e.g. 192.168.1.10/24")
    parser.add_argument("--split", type=int, metavar="N", help="split the network into N subnets")
    parser.add_argument("--json", action="store_true", help="print JSON")
    parser.add_argument("--version", action="version", version="subnet 0.1.0")
    args = parser.parse_args(argv)

    try:
        data = describe(args.network)
        parts = split(args.network, args.split) if args.split else []
    except ValueError as exc:
        print("subnet: {0}".format(exc), file=sys.stderr)
        return 2

    if args.json:
        import json

        print(json.dumps(dict(data, split=parts), indent=2))
        return 0

    print(render(data))
    if parts:
        print("")
        print("split into {0}:".format(len(parts)))
        for part in parts:
            print("  " + part)
    return 0


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())

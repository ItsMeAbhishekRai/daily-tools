# passgen

![demo](docs/demo.gif)

[![tools CI](https://github.com/ItsMeAbhishekRai/daily-tools/actions/workflows/tools-ci.yml/badge.svg)](https://github.com/ItsMeAbhishekRai/daily-tools/actions/workflows/tools-ci.yml)

Most "password generator" scripts reach for `random`, which is a Mersenne
Twister: watch 624 outputs and you can predict the rest. `passgen` uses
`secrets`, guarantees at least one character from every class you asked for, and
prints the entropy so you know whether the result is actually strong.

```
$ passgen
hV7!kq#Rm2@wLz9$TfBn  (123.6 bits, very strong)

$ passgen --length 24 --no-symbols
Qw8rTz3mKp6vHn2xLd9bJc4f  (143.2 bits, very strong)

$ passgen --phrase 4
Maple-Granite-Lantern-Zephyr  (35.2 bits, weak)

$ passgen --phrase 6 --separator .
Harbor.Saffron.Pebble.Willow.Juniper.Onyx  (52.8 bits, ok)
```

## Usage

```bash
passgen                          # one 20 character password, with entropy
passgen -l 32                    # longer
passgen -n 5                     # five of them
passgen --no-symbols             # for sites that refuse symbols
passgen --allow-ambiguous        # keep I l 1 O 0 o
passgen --phrase 6               # a six word passphrase
passgen --no-entropy             # only the secret, for scripting
```

## Reading the entropy number

| bits | verdict | what it means |
| --- | --- | --- |
| under 50 | weak | fine for a throwaway, not for an account you care about |
| 50 to 70 | ok | good enough with rate limiting in front of it |
| 70 to 90 | strong | good for anything online |
| over 90 | very strong | offline attacks are out of reach |

A four word passphrase is easy to remember but weaker than 16 random
characters. Six words is the point where it becomes both.

## Notes

- characters that look alike when read aloud (`I l 1 O 0 o`) are removed by
  default
- the entropy figure assumes the attacker knows your settings, which is the
  honest assumption

## License

MIT

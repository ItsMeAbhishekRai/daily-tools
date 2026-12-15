<p align="center"><img src="screenshots/preview.png" alt="aitext demo" width="820"></p>

# aitext

Summarise, rewrite or explain text with a model that runs on your machine.

![demo](screenshots/demo.gif)

## Introduction

Most "AI" command line tools quietly require a paid API key. `aitext` defaults to a
local Ollama server, so the text never leaves your machine and there is nothing to
sign up for. If you already have an OpenAI-compatible endpoint, point the tool at
it with two environment variables.

`--dry-run` prints the exact prompt without sending anything, which is also how you
see what this tool would do on a machine with no model installed.

Category: **AI Tools** &nbsp;|&nbsp; Difficulty: **medium** &nbsp;|&nbsp; Version: **0.1.0**

## Features

- summarise, rewrite or explain, with a prompt written for each job
- local Ollama by default - no API key, no data leaving the machine
- works with any OpenAI-compatible endpoint via AI_BASE_URL and AI_API_KEY
- `--dry-run` shows the prompt and sends nothing
- long input is truncated at a documented limit instead of failing
- clear error telling you how to install a model when none is running

## Screenshots / Demo

`screenshots/demo.gif` is a recording of the real thing: the commands in
`meta.json` are executed, their output captured, and the result played back frame
by frame. If the tool breaks, the demo breaks with it.

The still above is the final frame, saved as `screenshots/preview.png`.

## System Requirements

- Python 3.10 or newer
- No external dependencies - standard library only
- No root or sudo needed

## Installation

```bash
git clone https://github.com/ItsMeAbhishekRai/daily-tools.git
cd daily-tools/tools/aitext
python src/main.py --help
```

Or install it as a command:

```bash
pip install -e .
aitext --help
```

## Usage

| Command | What it does |
| --- | --- |
| `python src/main.py notes.txt` | summarise a file with the local model |
| `python src/main.py notes.txt --task rewrite` | tighten the wording |
| `python src/main.py notes.txt --dry-run` | see the prompt, send nothing |
| `cat log.txt | python src/main.py -t explain` | explain piped text |

## Command Examples

```bash
python src/main.py notes.txt --task summarize --dry-run
```

The prompt that would go to the model, plus which provider and model are in use.

## Supported Operating Systems

| OS | Status |
| --- | --- |
| Linux | supported |
| macOS | supported |
| Windows | supported (PowerShell or cmd) |
| Termux (Android) | supported |

CI runs from the repository root: GitHub only executes workflows stored in `.github/workflows/` at the root of a repo, so this tool is covered by [`tools-ci.yml`](../../.github/workflows/tools-ci.yml) instead of a workflow inside its own folder.

## Troubleshooting

****cannot reach the local model****

Install Ollama from ollama.com, run `ollama pull llama3.2`, then try again. Nothing is sent anywhere until that server is running.

****I want to use my own API****

Set AI_BASE_URL, AI_API_KEY and AI_MODEL. The key is read from the environment and never written to disk.

**Tests fail on import**

Run pytest from inside the tool folder - `tests/conftest.py` adds `src/` to the
path. From the repository root, use the CI workflow instead.

## Security & Privacy

- Defaults to a local model: your text is not uploaded anywhere.
- API keys are read from the environment, never stored, never logged.
- No telemetry. Nothing is sent unless you run it without --dry-run.
- The tool never sends your data anywhere unless the description above says it
  talks to the network
- No telemetry, no analytics, no tracking
- No secrets are stored; API keys, if any, are read from the environment

## License

MIT - see [LICENSE](LICENSE).

## Author / Credits

Built by [Abhishek Rai](https://github.com/ItsMeAbhishekRai) as part of
[daily-tools](https://github.com/ItsMeAbhishekRai/daily-tools) - one new tool
every day.

Contributions are welcome: see [CONTRIBUTING.md](CONTRIBUTING.md) and
[SECURITY.md](SECURITY.md).

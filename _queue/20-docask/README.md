<p align="center"><img src="screenshots/preview.png" alt="docask demo" width="820"></p>

# docask

Ask questions about your own notes, offline: retrieval first, model optional.

![demo](screenshots/demo.gif)

## Introduction

Document question answering usually means uploading your notes to someone else's
server. `docask` indexes a folder on your disk and ranks every paragraph against
your question with a small, explainable scoring function - no model, no network.

Add `--model` and the best passages are handed to a local Ollama model to be
written up as an answer. Either way, retrieval happens on your machine.

Category: **AI Tools** &nbsp;|&nbsp; Difficulty: **medium** &nbsp;|&nbsp; Version: **0.1.0**

## Features

- searches .md, .txt, .rst, .py, .json and .yml files in a folder
- ranks paragraphs by rare-word overlap, so specific words win over common ones
- shows the score and the file for every passage, so you can check the answer
- `--model` writes a prose answer with a local Ollama model
- `--json` for scripting; exit code 1 when nothing matches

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
cd daily-tools/tools/docask
python src/main.py --help
```

Or install it as a command:

```bash
pip install -e .
docask --help
```

## Usage

| Command | What it does |
| --- | --- |
| `python src/main.py notes --ask 'how do I rotate logs'` | list the best passages |
| `python src/main.py notes --ask 'rotate logs' --top 5` | more passages |
| `python src/main.py notes --ask 'rotate logs' --model llama3.2` | a written answer |
| `python src/main.py notes --ask 'logs' --json` | JSON output |

## Command Examples

```bash
python src/main.py docs --ask 'how do I rotate a log file'
```

Three ranked passages from three local files, with the score and file name.

## Supported Operating Systems

| OS | Status |
| --- | --- |
| Linux | supported |
| macOS | supported |
| Windows | supported (PowerShell or cmd) |
| Termux (Android) | supported |

CI runs from the repository root: GitHub only executes workflows stored in `.github/workflows/` at the root of a repo, so this tool is covered by [`tools-ci.yml`](../../.github/workflows/tools-ci.yml) instead of a workflow inside its own folder.

## Troubleshooting

****no passage mentions that****

The words in your question are not in the files. Try a word that appears in the text, or add the file to the folder.

****cannot reach the local model****

Install Ollama and run `ollama pull llama3.2`, or drop `--model` to just read the passages.

**Tests fail on import**

Run pytest from inside the tool folder - `tests/conftest.py` adds `src/` to the
path. From the repository root, use the CI workflow instead.

## Security & Privacy

- Reads only the folder you name. No network unless you pass --model.
- With --model, only the top passages are sent, to the local Ollama server.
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

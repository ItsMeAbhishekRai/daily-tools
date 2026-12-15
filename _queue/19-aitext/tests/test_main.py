import json

import pytest

import aitext_main as cli


def test_build_prompt_for_each_task():
    for task in ("summarize", "rewrite", "explain"):
        prompt = cli.build_prompt(task, "Some text about logs.")
        assert "Some text about logs." in prompt


def test_build_prompt_rejects_empty_text():
    with pytest.raises(ValueError):
        cli.build_prompt("summarize", "   ")


def test_build_prompt_rejects_unknown_task():
    with pytest.raises(ValueError):
        cli.build_prompt("translate", "hello")


def test_long_input_is_truncated():
    prompt = cli.build_prompt("rewrite", "x" * (cli.MAX_INPUT + 500))
    assert "[truncated]" in prompt


def test_provider_defaults_to_local_ollama():
    provider = cli.provider_from_env({})
    assert provider["kind"] == "ollama"
    assert provider["model"] == cli.DEFAULT_MODEL
    assert provider["api_key"] is None


def test_provider_uses_env_endpoint_when_key_is_present():
    provider = cli.provider_from_env(
        {"AI_BASE_URL": "https://api.example.com/v1/", "AI_API_KEY": "k", "AI_MODEL": "m"}
    )
    assert provider["kind"] == "openai"
    assert provider["base_url"] == "https://api.example.com/v1"
    assert provider["api_key"] == "k"
    assert provider["model"] == "m"


def test_ask_ollama_reads_the_response_field():
    def transport(url, payload, headers, timeout):
        assert url.endswith("/api/generate")
        assert json.loads(payload.decode())["stream"] is False
        return json.dumps({"response": "  a summary  "}).encode()

    provider = {"kind": "ollama", "base_url": "http://localhost:11434", "model": "llama3.2"}
    assert cli.ask("prompt", provider, transport=transport) == "a summary"


def test_ask_openai_sends_the_key_and_reads_the_message():
    seen = {}

    def transport(url, payload, headers, timeout):
        seen["url"] = url
        seen["auth"] = headers["Authorization"]
        return json.dumps({"choices": [{"message": {"content": "hello"}}]}).encode()

    provider = {"kind": "openai", "base_url": "https://api.example.com/v1",
                "model": "m", "api_key": "secret"}
    assert cli.ask("prompt", provider, transport=transport) == "hello"
    assert seen["url"].endswith("/chat/completions")
    assert seen["auth"] == "Bearer secret"


def test_missing_local_model_gives_a_usable_message():
    def transport(*_args):
        raise OSError("connection refused")

    provider = {"kind": "ollama", "base_url": "http://localhost:11434", "model": "llama3.2"}
    with pytest.raises(ValueError) as caught:
        cli.ask("prompt", provider, transport=transport)
    assert "ollama.com" in str(caught.value)


def test_dry_run_never_calls_the_network(tmp_path, capsys, monkeypatch):
    target = tmp_path / "notes.txt"
    target.write_text("Rotate logs every night.")
    monkeypatch.setattr(cli, "ask", lambda *a, **k: (_ for _ in ()).throw(AssertionError("called")))
    assert cli.main([str(target), "--dry-run"]) == 0
    out = capsys.readouterr().out
    assert "nothing was sent" in out
    assert "Rotate logs every night." in out


def test_missing_file_is_an_error(capsys):
    assert cli.main(["/nope/missing.txt"]) == 2


# --- regression tests for DT-20261215-039 and -040 --------------------------

def test_null_model_response_is_a_clean_error():
    provider = {"kind": "ollama", "base_url": "http://x", "model": "m", "api_key": None}
    transport = lambda url, payload, headers, timeout: b'{"response": null}'
    with pytest.raises(ValueError) as exc:
        cli.ask("p", provider, transport=transport)
    assert "unexpected" in str(exc.value)


def test_base_url_without_key_is_refused(tmp_path, monkeypatch, capsys):
    """It used to fall back to Ollama silently."""
    target = tmp_path / "a.txt"
    target.write_text("some text")
    monkeypatch.setenv("AI_BASE_URL", "https://api.example.com/v1")
    monkeypatch.delenv("AI_API_KEY", raising=False)
    assert cli.main([str(target), "--dry-run"]) == 2
    err = capsys.readouterr().err
    assert "AI_API_KEY" in err

import json

import pytest

import main as cli


def _doc(folder, name, text):
    path = folder / name
    path.write_text(text)
    return path


def test_tokenize_drops_stopwords_and_short_words():
    assert cli.tokenize("How do I rotate the log files?") == ["rotate", "log", "files"]


def test_chunking_splits_on_blank_lines():
    assert cli.chunk_text("one\n\ntwo\n\nthree") == ["one", "two", "three"]


def test_chunking_breaks_long_blocks():
    chunks = cli.chunk_text("word " * 400, max_chars=100)
    assert len(chunks) > 1
    assert all(len(chunk) <= 100 for chunk in chunks)


def test_load_docs_reads_text_files(tmp_path):
    _doc(tmp_path, "guide.md", "Rotate the logs every night.")
    _doc(tmp_path, "notes.txt", "Unrelated content about coffee.")
    docs = cli.load_docs(str(tmp_path))
    assert {doc["path"] for doc in docs} == {"guide.md", "notes.txt"}


def test_load_docs_skips_other_suffixes(tmp_path):
    _doc(tmp_path, "image.png", "not text")
    assert cli.load_docs(str(tmp_path)) == []


def test_search_finds_the_right_passage(tmp_path):
    _doc(tmp_path, "guide.md", "Rotate the logs every night with logrotate.")
    _doc(tmp_path, "coffee.md", "Coffee is best ground fresh.")
    docs = cli.load_docs(str(tmp_path))
    hits = cli.search("how do I rotate logs", docs)
    assert hits[0][1]["path"] == "guide.md"


def test_search_returns_nothing_for_an_unrelated_question(tmp_path):
    _doc(tmp_path, "guide.md", "Rotate the logs every night.")
    docs = cli.load_docs(str(tmp_path))
    assert cli.search("kubernetes ingress certificate", docs) == []


def test_search_respects_the_limit(tmp_path):
    for index in range(5):
        _doc(tmp_path, "file{0}.md".format(index), "log rotation number {0}".format(index))
    docs = cli.load_docs(str(tmp_path))
    assert len(cli.search("log rotation", docs, top=2)) == 2


def test_answer_prompt_includes_the_passages():
    hits = [(1.0, {"path": "a.md", "index": 0, "text": "Rotate nightly."})]
    prompt = cli.build_answer_prompt("how?", hits)
    assert "Rotate nightly." in prompt
    assert "a.md" in prompt
    assert "QUESTION: how?" in prompt


def test_ask_model_reads_the_response():
    def transport(url, payload, headers, timeout):
        return json.dumps({"response": " nightly "}).encode()

    assert cli.ask_model("p", "llama3.2", transport=transport) == "nightly"


def test_ask_model_gives_a_usable_error_when_missing():
    def transport(*_args):
        raise OSError("connection refused")

    try:
        cli.ask_model("p", "llama3.2", transport=transport)
    except ValueError as exc:
        assert "ollama.com" in str(exc)
    else:
        raise AssertionError("expected ValueError")


def test_render_lists_the_file_names():
    hits = [(2.5, {"path": "guide.md", "index": 0, "text": "Rotate the logs."})]
    text = cli.render("how do I rotate logs", hits)
    assert "guide.md" in text
    assert "best passages" in text


def test_render_says_when_nothing_matches():
    assert "no passage" in cli.render("kubernetes", [])


def test_main_lists_passages(tmp_path, capsys):
    _doc(tmp_path, "guide.md", "Rotate the logs every night with logrotate.")
    assert cli.main([str(tmp_path), "--ask", "rotate logs"]) == 0
    assert "guide.md" in capsys.readouterr().out


def test_main_exits_one_when_nothing_matches(tmp_path, capsys):
    _doc(tmp_path, "guide.md", "Rotate the logs every night.")
    assert cli.main([str(tmp_path), "--ask", "kubernetes ingress"]) == 1


def test_main_rejects_an_empty_folder(tmp_path, capsys):
    assert cli.main([str(tmp_path), "--ask", "anything"]) == 2


# --- regression tests for DT-20261215-038 and -039 --------------------------

def test_negative_top_is_rejected(tmp_path, capsys):
    (tmp_path / "a.md").write_text("Log rotation\n\nRotate the logs nightly.\n")
    assert cli.main([str(tmp_path), "-q", "rotate", "-k", "-1"]) == 2
    assert "at least 1" in capsys.readouterr().err


def test_zero_top_is_rejected(tmp_path):
    (tmp_path / "a.md").write_text("Log rotation\n\nRotate the logs nightly.\n")
    assert cli.main([str(tmp_path), "-q", "rotate", "-k", "0"]) == 2


def test_null_model_response_is_a_clean_error():
    """{'response': null} used to raise an uncaught AttributeError."""
    transport = lambda url, payload, headers, timeout: b'{"response": null}'
    with pytest.raises(ValueError) as exc:
        cli.ask_model("p", "m", transport=transport)
    assert "unexpected" in str(exc.value)

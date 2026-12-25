import json
import subprocess
import sys

import pytest

import minifier_main as cli


# --- HTML: the happy path ---------------------------------------------------

def test_html_comments_are_removed():
    html = "<p>hello</p><!-- secret note -->"
    assert cli.minify_html(html) == "<p>hello</p>"


def test_conditional_comment_is_kept():
    html = "<!--[if IE]><p>old</p><![endif]--><p>x</p>"
    out = cli.minify_html(html)
    assert "<!--[if IE]>" in out
    assert out.endswith("<p>x</p>")


def test_text_whitespace_collapses_to_one_space():
    assert cli.minify_html("<p>  hello   world \n </p>") == "<p> hello world </p>"


def test_whitespace_inside_tags_is_removed():
    html = '<div   class = "a"    id="b"   >x</div>'
    assert cli.minify_html(html) == '<div class="a" id="b">x</div>'


def test_quoted_attribute_values_are_untouched():
    html = '<a title="a  b   c" href="/x?y=1">t</a>'
    assert cli.minify_html(html) == '<a title="a  b   c" href="/x?y=1">t</a>'


def test_closing_tags_are_normalised():
    assert cli.minify_html("<div>x</ div >") == "<div>x</div>"


def test_self_closing_tag_keeps_its_slash():
    assert cli.minify_html('<img src="a.png"   />') == '<img src="a.png"/>'


def test_default_keeps_one_space_between_inline_tags():
    html = "<span>a</span>   <span>b</span>"
    assert cli.minify_html(html) == "<span>a</span> <span>b</span>"


def test_aggressive_drops_whitespace_between_tags():
    html = "<div>\n  <p>a</p>\n  <p>b</p>\n</div>"
    assert cli.minify_html(html, aggressive=True) == "<div><p>a</p><p>b</p></div>"


def test_pre_content_is_preserved_verbatim():
    html = "<pre>\n  a   b\n    c\n</pre>"
    assert cli.minify_html(html) == html


def test_textarea_content_is_preserved_verbatim():
    html = "<textarea>  keep\n   this  </textarea>"
    assert cli.minify_html(html) == html


def test_script_and_style_content_is_preserved_verbatim():
    html = "<script>\n  var a = 1;   // keep\n</script><style>\n  p { color: red; }\n</style>"
    assert cli.minify_html(html) == html


def test_stray_less_than_is_text():
    assert cli.minify_html("<p>1 < 2</p>") == "<p>1 < 2</p>"


def test_doctype_is_kept_as_is():
    html = "<!DOCTYPE html>\n<html>\n<body>x</body>\n</html>"
    assert cli.minify_html(html).startswith("<!DOCTYPE html>")


def test_unterminated_comment_is_left_alone():
    html = "<p>x</p><!-- never closed"
    assert cli.minify_html(html) == html


def test_unclosed_tag_is_left_alone():
    html = '<p>x</p><div class="a"'
    assert cli.minify_html(html) == html


def test_html_minify_is_idempotent():
    html = (
        "<!DOCTYPE html>\n<html>\n  <head>\n    <!-- note -->\n    <title> A  B </title>\n"
        "  </head>\n  <body>\n    <pre>\n  raw\n</pre>\n    <p>hi</p>\n  </body>\n</html>\n"
    )
    once = cli.minify_html(html)
    assert cli.minify_html(once) == once


# --- CSS --------------------------------------------------------------------

def test_css_comments_are_removed():
    css = "/* base */\nbody { color: red; }"
    assert cli.minify_css(css) == "body{color:red}"


def test_css_last_semicolon_is_dropped():
    assert cli.minify_css("a { color: red; margin: 0; }") == "a{color:red;margin:0}"


def test_css_keeps_space_that_separates_selectors_and_media():
    css = "@media screen and (min-width: 600px) { a > b { color: red; } }"
    assert cli.minify_css(css) == "@media screen and (min-width:600px){a>b{color:red}}"


def test_css_keeps_strings_intact():
    css = 'p::after { content: "a ; b /* not a comment */"; }'
    assert cli.minify_css(css) == 'p::after{content:"a ; b /* not a comment */"}'


def test_css_keeps_calc_spacing():
    css = "div { width: calc(100% - 20px); }"
    assert cli.minify_css(css) == "div{width:calc(100% - 20px)}"


def test_css_keeps_space_before_important():
    assert cli.minify_css("a { color: red !important; }") == "a{color:red !important}"


def test_css_unterminated_comment_is_left_alone():
    css = "a { color: red; } /* oops"
    assert cli.minify_css(css).endswith("/* oops")


def test_css_minify_is_idempotent():
    css = "/* c */\nbody {\n  margin: 0;\n  padding: 0;\n}\n"
    once = cli.minify_css(css)
    assert cli.minify_css(once) == once


# --- type detection ---------------------------------------------------------

def test_detect_type_by_extension():
    assert cli.detect_type("body { }", "page.HTML") == "html"
    assert cli.detect_type("<p>x</p>", "style.css") == "css"


def test_detect_type_by_content():
    assert cli.detect_type("<!DOCTYPE html><html></html>") == "html"
    assert cli.detect_type("body { color: red; }") == "css"


# --- CLI --------------------------------------------------------------------

def write(tmp_path, name, text):
    target = tmp_path / name
    target.write_text(text, encoding="utf-8")
    return target


def test_cli_prints_minified_html_and_report(tmp_path, capsys):
    path = write(tmp_path, "index.html", "<p>  hi   there </p><!-- x -->\n")
    assert cli.main([str(path)]) == 0
    captured = capsys.readouterr()
    assert captured.out == "<p> hi there </p>\n"
    assert "html," in captured.err
    assert "saved" in captured.err


def test_cli_output_file_keeps_exact_bytes(tmp_path, capsys):
    path = write(tmp_path, "style.css", "/* c */\nbody {\n  color: red;\n}\n")
    target = tmp_path / "style.min.css"
    assert cli.main([str(path), "-o", str(target)]) == 0
    assert target.read_text(encoding="utf-8") == "body{color:red}"
    assert "saved" in capsys.readouterr().out


def test_cli_json_report(tmp_path, capsys):
    path = write(tmp_path, "a.html", "<p>  x  </p>")
    assert cli.main([str(path), "--json"]) == 0
    stats = json.loads(capsys.readouterr().err)
    assert stats["type"] == "html"
    assert stats["original_bytes"] == len("<p>  x  </p>")
    assert stats["minified_bytes"] == len("<p> x </p>")
    assert stats["saved_bytes"] == stats["original_bytes"] - stats["minified_bytes"]


def test_cli_check_fails_on_unminified_input(tmp_path, capsys):
    path = write(tmp_path, "a.html", "<p>  x  </p>")
    assert cli.main([str(path), "--check"]) == 1
    assert capsys.readouterr().out == ""


def test_cli_check_passes_on_minified_input(tmp_path):
    path = write(tmp_path, "a.html", "<p> x </p>")
    assert cli.main([str(path), "--check"]) == 0


def test_cli_check_and_output_together_are_refused(tmp_path, capsys):
    path = write(tmp_path, "a.html", "<p>x</p>")
    assert cli.main([str(path), "--check", "-o", str(tmp_path / "out.html")]) == 2
    assert "drop --output" in capsys.readouterr().err


def test_cli_missing_file_exits_two(tmp_path, capsys):
    assert cli.main([str(tmp_path / "nope.html")]) == 2
    assert capsys.readouterr().err.startswith("minifier: ")


def test_cli_refuses_to_overwrite_its_input(tmp_path, capsys):
    path = write(tmp_path, "a.html", "<p>  x  </p>")
    assert cli.main([str(path), "-o", str(path)]) == 2
    assert "refusing to overwrite" in capsys.readouterr().err
    assert path.read_text(encoding="utf-8") == "<p>  x  </p>"


def test_cli_refuses_invalid_utf8(tmp_path, capsys):
    path = tmp_path / "bad.html"
    path.write_bytes(b"<p>\xff\xfe</p>")
    assert cli.main([str(path)]) == 2
    assert "UTF-8" in capsys.readouterr().err


def test_cli_refuses_input_over_the_size_limit(tmp_path, capsys, monkeypatch):
    monkeypatch.setattr(cli, "MAX_BYTES", 16)
    path = write(tmp_path, "big.html", "<p>" + "x" * 100 + "</p>")
    assert cli.main([str(path)]) == 2
    assert "limit" in capsys.readouterr().err


def test_cli_explicit_type_overrides_extension(tmp_path, capsys):
    path = write(tmp_path, "weird.txt", "body { color: red; }")
    assert cli.main([str(path), "-t", "css"]) == 0
    assert capsys.readouterr().out == "body{color:red}\n"


def test_cli_strips_utf8_bom(tmp_path, capsys):
    path = tmp_path / "bom.html"
    path.write_bytes(b"\xef\xbb\xbf<p> x </p>")
    assert cli.main([str(path)]) == 0
    assert capsys.readouterr().out == "<p> x </p>\n"


def test_shim_runs_as_a_script():
    result = subprocess.run(
        [sys.executable, "src/main.py", "--version"],
        cwd=str(__import__("pathlib").Path(__file__).resolve().parent.parent),
        capture_output=True, text=True,
    )
    assert result.returncode == 0
    assert "minifier 0.1.0" in result.stdout

"""Tests for the LaTeX-escape helpers in ``report_io``.

The master report ``\\input``s plain-text captions produced by Part B/C
scripts. Those captions can contain ``%``, ``_``, ``&``, and so on, each
of which has to be escaped before the file is included or LaTeX will
either silently drop content (``%`` starts a comment) or fail to compile
(``_`` outside math mode).

The first implementation of ``escape_latex`` ran the substitutions in a
``str.replace`` loop. That re-escapes the ``{}`` emitted by the
backslash, caret and tilde replacements on later iterations: ``a\\b``
came out as ``a\\textbackslash\\{\\}b``, which prints ``a\\{}b`` in LaTeX
rather than the intended ``a\\b`` (PR #38 review, Jimmy Zhang). These
tests pin the one-pass fix.
"""

from pathlib import Path

from report_io import escape_latex, write_latex_caption


def test_identity_on_text_without_specials():
    assert escape_latex("hello world 123") == "hello world 123"


def test_empty_string():
    assert escape_latex("") == ""


def test_backslash_renders_as_literal():
    # Regression: the sequential-replace implementation returned
    # ``r"a\textbackslash\{\}b"`` here.
    assert escape_latex("a\\b") == r"a\textbackslash{}b"


def test_each_special_character_once():
    assert escape_latex("&") == r"\&"
    assert escape_latex("%") == r"\%"
    assert escape_latex("$") == r"\$"
    assert escape_latex("#") == r"\#"
    assert escape_latex("_") == r"\_"
    assert escape_latex("{") == r"\{"
    assert escape_latex("}") == r"\}"
    assert escape_latex("~") == r"\textasciitilde{}"
    assert escape_latex("^") == r"\textasciicircum{}"


def test_mixed_caption_text():
    """Realistic caption fragment with five different specials."""
    src = "S = 1% (CS2) & 50_bar ~0.03 ^1"
    want = r"S = 1\% (CS2) \& 50\_bar \textasciitilde{}0.03 \textasciicircum{}1"
    assert escape_latex(src) == want


def test_tilde_and_caret_braces_not_reescaped():
    """The ``{}`` written by ``\\textasciitilde{}`` must survive intact."""
    assert escape_latex("~{") == r"\textasciitilde{}\{"
    assert escape_latex("^}") == r"\textasciicircum{}\}"


def test_write_latex_caption_round_trip(tmp_path: Path):
    src = tmp_path / "caption.txt"
    dst = tmp_path / "out.tex"
    src.write_text("spread = 1% & frequency_label", encoding="utf-8")
    write_latex_caption(src, dst)
    assert dst.read_text(encoding="utf-8") == r"spread = 1\% \& frequency\_label"

from arkamin.wordlist import load_wordlist, parse_wordlist


def test_parse_skips_comments_and_blanks():
    text = "# comment\n\n/admin\nlogin\n/admin\n"
    assert parse_wordlist(text) == ["/admin", "/login"]


def test_parse_normalises_leading_slash():
    assert parse_wordlist("foo\n/bar") == ["/foo", "/bar"]


def test_bundled_wordlist_loads_nonempty():
    paths = load_wordlist()
    assert len(paths) > 20
    assert all(p.startswith("/") for p in paths)
    assert "/admin" in paths
    assert len(paths) == len(set(paths))  # de-duplicated

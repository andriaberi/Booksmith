import booksmith


def test_has_a_version() -> None:
    assert isinstance(booksmith.__version__, str)
    assert booksmith.__version__

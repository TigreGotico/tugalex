"""Construction of :class:`tugalex.TugaLexicon` emits no warning."""
import warnings

from tugalex import TugaLexicon


def test_construction_is_silent():
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        TugaLexicon()

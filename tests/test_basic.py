import contextlib
import io
import warnings

import numpy as np
import pytest
from uhi.numpy_plottable import ensure_plottable_histogram

import histoprint as hp
from histoprint.formatter import HistFormatter, Hixel


def test_hist():
    """Poor man's unit tests."""

    A = np.random.randn(1000) - 2
    B = np.random.randn(1000)
    C = np.random.randn(1000) + 2
    D = np.random.randn(500) * 2

    hp.text_hist(B)
    hp.text_hist(
        B, bins=[-5, -3, -2, -1, -0.5, 0, 0.5, 1, 2, 3, 5], title="Variable bin widths"
    )

    histA = np.histogram(A, bins=15, range=(-5, 5))
    histB = np.histogram(B, bins=15, range=(-5, 5))
    histC = np.histogram(C, bins=15, range=(-5, 5))
    histD = np.histogram(D, bins=15, range=(-5, 5))
    histAll = ([histA[0], histB[0], histC[0], histD[0]], histA[1])

    hp.print_hist(histAll, title="Overlays", labels="ABCDE")
    hp.print_hist(
        histAll,
        title="Stacks",
        stack=True,
        symbols="      ",
        bg_colors="rgbcmy",
        labels="ABCDE",
        max_count=600.0,
    )
    hp.print_hist(
        histAll,
        title="Summaries",
        symbols=r"=|\/",
        use_color=False,
        labels=["AAAAAAAAAAAAAAAA", "B", "CCCCCCCCCCCCC", "D"],
        summary=True,
    )
    hp.print_hist(
        (histAll[0][:3], histAll[1]),
        title="No composition",
        labels=["A", "B", "C"],
    )


def test_width():
    """Test output width."""
    hist = np.histogram(np.random.randn(100) / 1000)
    f = io.StringIO()
    hp.print_hist(hist, file=f, columns=30, use_color=False)
    f.flush()
    f.seek(0)
    n_max = 0
    for line in f:
        print(line, end="")
        n = len(line.rstrip())
        n_max = np.max((n, n_max))
    assert n_max == 30

    hist = (np.array((100.5, 17.5)), np.array((0, 1, 2)))
    f = io.StringIO()
    hp.print_hist(hist, file=f, columns=30, use_color=False)
    f.flush()
    f.seek(0)
    n_max = 0
    for line in f:
        print(line, end="")
        n = len(line.rstrip())
        n_max = np.max((n, n_max))
    assert n_max == 30


def test_nan():
    """Test dealing with nan values."""

    data = np.arange(7, dtype=float)
    data[5] = np.nan
    bins = np.arange(8)
    hp.print_hist((data, bins))


def test_boost():
    """Test boost-histogram if it is available."""

    bh = pytest.importorskip("boost_histogram")

    hist = bh.Histogram(bh.axis.Regular(20, -3, 3))
    hist.fill(np.random.randn(1000))
    hp.print_hist(hist, title="Boost Histogram")


def test_uproot():
    """Test uproot histograms if it is available."""

    pytest.importorskip("awkward")
    uproot = pytest.importorskip("uproot")

    with uproot.open("tests/data/histograms.root") as F:
        hist = F["one"]

    with contextlib.suppress(Exception):
        # Works with uproot 3
        hist.show()
    hp.print_hist(hist, title="uproot TH1")


def test_stack():
    A = np.random.randn(1000) - 2
    B = np.random.randn(1000)
    C = np.random.randn(1000) + 2
    D = np.random.randn(500) * 2

    hp.text_hist(B)
    hp.text_hist(
        B, bins=[-5, -3, -2, -1, -0.5, 0, 0.5, 1, 2, 3, 5], title="Variable bin widths"
    )

    histA = np.histogram(A, bins=15, range=(-5, 5))
    histB = np.histogram(B, bins=15, range=(-5, 5))
    histC = np.histogram(C, bins=15, range=(-5, 5))
    histD = np.histogram(D, bins=15, range=(-5, 5))
    histAll = ([histA[0], histB[0], histC[0], histD[0]], histA[1])

    hA = ensure_plottable_histogram(histA)
    hB = ensure_plottable_histogram(histB)
    hC = ensure_plottable_histogram(histC)
    hD = ensure_plottable_histogram(histD)

    hist_stack = [hA, hB, hC, hD]

    out1 = io.StringIO()
    out2 = io.StringIO()

    hp.print_hist(histAll, file=out1, title="Overlays", labels="ABCD")
    hp.print_hist(hist_stack, file=out2, title="Overlays", labels="ABCD")

    assert out1.getvalue() == out2.getvalue()


@pytest.mark.parametrize(
    ("edges", "offset"),
    [([1e6, 1e6 + 10, 1e6 + 20], 1.0), ([0.0, 1e-10, 2e-10], 1e-9)],
)
def test_overlay_rejects_different_bin_edges(edges, offset):
    values = np.array([1, 2])
    first = ensure_plottable_histogram((values, np.asarray(edges)))
    second = ensure_plottable_histogram((values, np.asarray(edges) + offset))

    with pytest.raises(
        ValueError, match="All histograms must share the same bin edges"
    ):
        hp.print_hist([first, second], file=io.StringIO())


def test_rich_histogram():
    """Test updating the values of a histogram object."""
    rich = pytest.importorskip("rich")

    from histoprint.rich import (  # noqa: PLC0415 - Conditional import for optional rich support
        RichHistogram,
    )

    A = np.random.randn(1000) - 2
    B = np.random.randn(1000) + 2

    hA = np.histogram(A, bins=np.linspace(-5, 5, 11))
    hB = np.histogram(B, bins=hA[1])

    hist = RichHistogram(hA, columns=30)

    rich.print(hist)

    # Update values
    count = hA[0]
    count += hB[0]

    rich.print(hist)

    from rich.table import (  # noqa: PLC0415 - Conditional import for optional rich support
        Table,
    )

    tab = Table(title="Test table")
    tab.add_column("left justify", justify="left", width=29)
    tab.add_column("center justify", justify="center", width=35)
    tab.add_column("right justify", justify="right", width=35)

    from rich.align import (  # noqa: PLC0415 - Conditional import for optional rich support
        Align,
    )

    tab.add_row(hist, Align.center(hist), Align.right(hist))

    rich.print(tab)


def test_hixel_same_symbol_overlay():
    """Re-adding the same composing symbol must keep the glyph (issue #159)."""
    h = Hixel("/", "W", "0", use_color=False, compose=" ")
    h.add("/", "W", "0")
    # The composing character must survive, not be erased to None.
    assert h.compose == "/"
    # And the rendered Hixel must still contain the "/" composing glyph.
    assert "⃫" in h.render()


def test_integer_edges():
    """Integer bin edges must not crash the formatter (issue #159)."""
    # Through HistFormatter directly.
    HistFormatter(np.arange(5), columns=40).format_histogram(np.zeros(4))

    # Through print_hist with an integer-edge tuple.
    f = io.StringIO()
    hist = (np.array([1, 2, 3, 4]), np.arange(5))
    hp.print_hist(hist, file=f, columns=40, use_color=False)
    assert f.getvalue()

    # And with plain Python list edges.
    hist = (np.array([1, 2, 3, 4]), [0.0, 1.0, 2.0, 3.0, 4.0])
    hp.print_hist(hist, file=io.StringIO(), columns=40, use_color=False)


@pytest.mark.parametrize("scale", [100.0, 0.01])
def test_summary_uses_original_bin_units(scale):
    """The common exponent scales the tick labels only."""
    edges = np.array([1, 2, 3]) * scale
    formatter = HistFormatter(
        edges, columns=48, lines=10, summary=True, use_color=False
    )
    lines = formatter.format_histogram([1, 1]).splitlines()

    assert "x 10^" in lines[0]
    assert lines[-2].split() == ["Avg:", f"{2 * scale:.2e}"]
    assert lines[-1].split() == ["Std:", f"{0.5 * scale:.2e}"]


def test_degenerate_edges_no_warning():
    """All-zero / degenerate edges must not emit numpy RuntimeWarnings."""
    f = io.StringIO()
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        hp.print_hist((np.zeros(4), np.zeros(5)), file=f, columns=40, use_color=False)
    # The bogus "x 10^+nan" exponent label must not appear.
    assert "nan" not in f.getvalue()


def test_empty_list_raises():
    """An empty input sequence must raise a clear ValueError (issue #159)."""
    with pytest.raises(ValueError, match="empty"):
        hp.print_hist([], file=io.StringIO())


def _rendered_rows(hist, **kwargs):
    out = io.StringIO()
    hp.print_hist(hist, file=out, columns=40, use_color=False, **kwargs)
    # rows after the axis line, without the legend
    return [
        line
        for line in out.getvalue().splitlines()[1:]
        if "_" in line or line.startswith("         ")
    ]


@pytest.mark.parametrize(
    ("counts", "kwargs"),
    [
        ([-1.0, -2.0, -3.0], {}),
        ([[4.0, 4.0], [-2.0, 1.0]], {"stack": True, "symbols": "=|"}),
        ([[4.0, 4.0], [-1.0, 1.0]], {"symbols": "=|"}),
    ],
)
def test_negative_bin_contents_stay_within_columns(counts, kwargs):
    hist = (np.array(counts), np.linspace(0, 1, np.shape(counts)[-1] + 1))
    for line in _rendered_rows(hist, **kwargs):
        assert len(line) <= 40, line


def test_negative_bin_contents_are_not_drawn():
    hist = (np.array([[4.0, 4.0], [-1.0, 1.0]]), np.linspace(0, 1, 3))
    rows = _rendered_rows(hist, symbols="=|")
    half = len(rows) // 2
    first_bin, second_bin = rows[:half], rows[half:]
    # the second histogram only appears (as an overlay) in the bin where it is positive
    assert all("╪" not in row for row in first_bin)
    assert all("╪" in row for row in second_bin)


def test_all_negative_histogram_draws_nothing():
    rows = _rendered_rows((np.array([-1.0, -2.0, -3.0]), np.linspace(0, 1, 4)))
    assert all("█" not in row for row in rows)

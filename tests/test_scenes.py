import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pytest  # noqa: E402

from hat.config import LONG, SHORT  # noqa: E402
from hat.scenes import make_scene  # noqa: E402
from hat.script import load_project  # noqa: E402


def _all_visuals():
    for name in ("p01-solar", "p02-cities"):
        p = load_project(name)
        for piece in p.pieces():
            for seg in piece.segments:
                yield p, piece.kind, seg.id, seg.visual


@pytest.mark.parametrize("project,kind,sid,visual", list(_all_visuals()), ids=lambda v: v if isinstance(v, str) else None)
def test_every_scene_draws(project, kind, sid, visual):
    f = LONG if kind == "long" else SHORT
    fig = plt.figure(figsize=(f.width / 100 / 4, f.height / 100 / 4), dpi=100)
    sc = make_scene(visual, project, f)
    for t in (0.0, 2.0, 9.0):
        sc.draw(fig, t, 10.0, overlay="caption" if kind == "short" else None)
    plt.close(fig)

from hat import data


def test_extracts_and_manifest():
    man = data.load_manifest()["files"]
    for ds in data.load_sources():
        df = data.table(ds)
        assert {"entity", "year"} <= set(df.columns)
        assert any(v["dataset"] == ds and len(v["sha256"]) == 64 for v in man.values())


def test_derived_columns_consistent():
    df = data.table("gapminder_urban")
    w = df[(df.entity == "World") & (df.year == 2024)].iloc[0]
    assert abs(w.total_pop - w.urban_pop - w.rural_pop) < 1

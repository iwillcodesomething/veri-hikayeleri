"""Automatic fact check: every number a viewer hears or reads must match data.

Each claim in script.yaml states the text as written ("shown") and how to get
the value from a committed data extract. Every numeric token in narration and
on-screen text must be covered by a claim (or an explicitly allowed number).
"""
from __future__ import annotations

import ast
import math
import operator
from dataclasses import dataclass, field

import pandas as pd

from . import data
from .script import Project, numbers_in, visual_strings

_OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv,
        ast.Pow: operator.pow, ast.USub: operator.neg, ast.Gt: operator.gt, ast.Lt: operator.lt,
        ast.GtE: operator.ge, ast.LtE: operator.le, ast.Eq: operator.eq, ast.NotEq: operator.ne}
_FUNCS = {"abs": abs, "min": min, "max": max, "round": round, "log2": math.log2, "log": math.log}


def safe_eval(expr: str, env: dict):
    """Arithmetic/comparison only; no attribute access, no calls except a whitelist."""
    def ev(node):
        if isinstance(node, ast.Expression):
            return ev(node.body)
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            return node.value
        if isinstance(node, ast.Name):
            if node.id not in env:
                raise KeyError(f"tanımsız değişken {node.id}")
            return env[node.id]
        if isinstance(node, ast.BinOp) and type(node.op) in _OPS:
            return _OPS[type(node.op)](ev(node.left), ev(node.right))
        if isinstance(node, ast.UnaryOp) and type(node.op) in _OPS:
            return _OPS[type(node.op)](ev(node.operand))
        if isinstance(node, ast.BoolOp):
            vals = [ev(v) for v in node.values]
            return all(vals) if isinstance(node.op, ast.And) else any(vals)
        if isinstance(node, ast.Compare) and len(node.ops) == 1 and type(node.ops[0]) in _OPS:
            return _OPS[type(node.ops[0])](ev(node.left), ev(node.comparators[0]))
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in _FUNCS:
            return _FUNCS[node.func.id](*[ev(a) for a in node.args])
        raise ValueError(f"izin verilmeyen ifade: {ast.dump(node)[:60]}")
    return ev(ast.parse(expr, mode="eval"))


def _query(q: dict) -> float:
    return data.value(q["dataset"], q["entity"], q["year"], q["column"])


def _country_rows(dataset: str, year: int) -> pd.DataFrame:
    df = data.table(dataset)
    df = df[df.year == int(year)]
    if "iso_code" in df.columns:  # OWID: aggregates have no ISO code
        df = df[df.iso_code.notna() & ~df.iso_code.astype(str).str.startswith("OWID")]
    return df[~df.entity.isin(data.aggregates(dataset))]


def evaluate(claim: dict, claims: dict | None = None) -> float:
    kind = claim.get("kind", "value")
    if kind == "value":
        return _query(claim)
    if kind == "derived":
        env = {}
        for k, v in claim["vars"].items():
            if "claim" in v:
                if claims is None or v["claim"] not in claims:
                    raise KeyError(f"başvurulan iddia yok: {v['claim']}")
                env[k] = evaluate(claims[v["claim"]], claims)
            else:
                env[k] = _query(v)
        return float(safe_eval(claim["expr"], env))
    if kind == "first_year":
        ser = {k: data.series(v["dataset"], v["entity"], v["column"]) for k, v in claim["vars"].items()}
        years = sorted(set.intersection(*[set(s.index) for s in ser.values()]))
        if "from" in claim and years and years[0] > claim["from"]:
            raise data.DataError(f"veri {years[0]} yılında başlıyor, iddia {claim['from']} diyor")
        for y in years:
            if y < claim.get("from", -10**9):
                continue
            if safe_eval(claim["cond"], {k: s.loc[y] for k, s in ser.items()}):
                return float(y)
        raise data.DataError(f"koşul hiç sağlanmadı: {claim['cond']}")
    if kind == "peak_year":
        s = data.series(claim["dataset"], claim["entity"], claim["column"], claim.get("from"), claim.get("to"))
        return float(s.idxmax())
    if kind == "rank":
        df = _country_rows(claim["dataset"], claim["year"])
        if claim.get("where"):
            df = df[[bool(safe_eval(claim["where"], r.to_dict())) for _, r in df.fillna(float("nan")).iterrows()]]
        df = df.dropna(subset=[claim["column"]]).sort_values(claim["column"], ascending=bool(claim.get("ascending", False)),
                                                            kind="stable").reset_index(drop=True)
        if claim.get("strict"):  # rank 1 only if no other entity ties with the same value
            v = df.loc[df.entity == claim["entity"], claim["column"]]
            if len(v):
                better = df[claim["column"]] < v.iloc[0] if claim.get("ascending") else df[claim["column"]] > v.iloc[0]
                ties = (df[claim["column"]] == v.iloc[0]) & (df.entity != claim["entity"])
                return float(better.sum() + ties.sum() + 1)
        hit = df.index[df.entity == claim["entity"]]
        if len(hit) == 0:
            raise data.DataError(f"{claim['entity']} sıralamada yok")
        return float(hit[0] + 1)
    if kind == "change_rank":
        df = data.table(claim["dataset"])
        if "iso_code" in df.columns:
            df = df[df.iso_code.notna() & ~df.iso_code.astype(str).str.startswith("OWID")]
        df = df[df.entity != "World"].sort_values(["entity", "year"]).copy()
        df["_d"] = df.groupby("entity")[claim["column"]].diff()
        df["_gap"] = df.groupby("entity")["year"].diff()
        df = df[df._gap == 1]
        if claim.get("where"):
            df = df[[bool(safe_eval(claim["where"], r.to_dict())) for _, r in df.iterrows()]]
        df = df.dropna(subset=["_d"]).sort_values("_d", ascending=False).reset_index(drop=True)
        hit = df.index[(df.entity == claim["entity"]) & (df.year == int(claim["year"]))]
        if len(hit) == 0:
            raise data.DataError("varlık/yıl sıralamada yok")
        return float(hit[0] + 1)
    if kind == "span_rank":
        a = _country_rows(claim["dataset"], claim["start"]).set_index("entity")[claim["column"]]
        b = _country_rows(claim["dataset"], claim["end"])
        if claim.get("where"):
            b = b[[bool(safe_eval(claim["where"], r.to_dict())) for _, r in b.iterrows()]]
        b = b.set_index("entity")[claim["column"]]
        # ascending: true ranks the biggest fall first (e.g. working hours cut the most)
        d = (b - a.reindex(b.index)).dropna().sort_values(ascending=bool(claim.get("ascending", False)))
        if claim["entity"] not in d.index:
            raise data.DataError(f"{claim['entity']} değişim sıralamasında yok")
        return float(list(d.index).index(claim["entity"]) + 1)
    if kind == "monotonic":
        s = data.series(claim["dataset"], claim["entity"], claim["column"], claim.get("from"), claim.get("to"))
        d = s.diff().dropna()
        return 1.0 if (d > 0).all() else 0.0
    if kind == "missing":
        try:
            _query(claim)
            return 0.0
        except data.DataError:
            return 1.0
    if kind == "assert":
        env = {}
        for k, v in claim["vars"].items():
            env[k] = evaluate(claims[v["claim"]], claims) if "claim" in v else _query(v)
        return 1.0 if safe_eval(claim["expr"], env) else 0.0
    if kind == "count_peaked":
        # entities whose maximum (between from and to) falls in or before `year`
        df = data.table(claim["dataset"])
        df = df[~df.entity.isin(data.aggregates(claim["dataset"]))]
        df = df[(df.year >= claim.get("from", -10**9)) & (df.year <= claim.get("to", 10**9))].dropna(subset=[claim["column"]])
        if claim.get("where"):
            df = df[[bool(safe_eval(claim["where"], r.to_dict())) for _, r in df.iterrows()]]
        peaks = df.loc[df.groupby("entity")[claim["column"]].idxmax(), "year"]
        return float((peaks <= int(claim["year"])).sum())
    if kind == "count_pair":
        # entities for which cond(a, b) holds, a = value in year a, b = value in year b
        a = _country_rows(claim["dataset"], claim["a"])
        b = _country_rows(claim["dataset"], claim["b"])
        if claim.get("where"):
            b = b[[bool(safe_eval(claim["where"], r.to_dict())) for _, r in b.iterrows()]]
        a = a.set_index("entity")[claim["column"]]
        b = b.set_index("entity")[claim["column"]]
        both = [e for e in b.index if e in a.index and pd.notna(a[e]) and pd.notna(b[e])]
        return float(sum(bool(safe_eval(claim["cond"], {"a": a[e], "b": b[e]})) for e in both))
    if kind == "count":
        df = _country_rows(claim["dataset"], claim["year"])
        return float(sum(bool(safe_eval(claim["where"], r.to_dict())) for _, r in df.iterrows()))
    if kind == "total":
        # sum of a per-country expression (e.g. people offline = (100 - internet) / 100 * pop) over countries with data
        df = _country_rows(claim["dataset"], claim["year"])
        if claim.get("where"):
            df = df[[bool(safe_eval(claim["where"], r.to_dict())) for _, r in df.iterrows()]]
        need = claim.get("needs", [])
        df = df.dropna(subset=need) if need else df
        return float(sum(safe_eval(claim["expr"], r.to_dict()) for _, r in df.iterrows()))
    if kind == "wmean":
        # weighted mean of `column` over countries with data (e.g. share of the world online, weighted by pop)
        df = _country_rows(claim["dataset"], claim["year"])
        if claim.get("where"):
            df = df[[bool(safe_eval(claim["where"], r.to_dict())) for _, r in df.iterrows()]]
        wcol = claim.get("weight", "pop")
        df = df.dropna(subset=[wcol, claim["column"]])
        total = float(df[wcol].sum())
        if total <= 0:
            raise data.DataError("ağırlık toplamı sıfır")
        return float((df[claim["column"]] * df[wcol]).sum()) / total
    if kind == "share":
        # percent of the total `weight` (e.g. pop) living in countries where `cond` holds; `where` limits the set
        df = _country_rows(claim["dataset"], claim["year"])
        if claim.get("where"):
            df = df[[bool(safe_eval(claim["where"], r.to_dict())) for _, r in df.iterrows()]]
        wcol = claim.get("weight", "pop")
        df = df.dropna(subset=[wcol])
        total = float(df[wcol].sum())
        if total <= 0:
            raise data.DataError("ağırlık toplamı sıfır")
        hit = [bool(safe_eval(claim["cond"], r.to_dict())) for _, r in df.iterrows()]
        return float(df.loc[hit, wcol].sum()) / total * 100
    raise ValueError(f"bilinmeyen iddia türü {kind}")


def _decimals(shown: str) -> int:
    s = shown.replace(",", "")
    return len(s.split(".")[1]) if "." in s else 0


@dataclass
class ClaimResult:
    id: str
    shown: str
    actual: float | None
    ok: bool
    note: str
    source: str


@dataclass
class Report:
    results: list[ClaimResult] = field(default_factory=list)
    uncovered: list[tuple[str, str, str]] = field(default_factory=list)  # piece, where, number
    unused: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return all(r.ok for r in self.results) and not self.uncovered

    def markdown(self) -> str:
        lines = ["| İddia | Senaryoda | Veride | Sonuç | Kaynak |", "|---|---|---|---|---|"]
        for r in self.results:
            act = "-" if r.actual is None else f"{r.actual:,.4g}"
            lines.append(f"| {r.id} | {r.shown} | {act} | {'✅' if r.ok else '❌ ' + r.note} | {r.source} |")
        if self.uncovered:
            lines.append("\n**Kaynağı gösterilmemiş rakamlar:**")
            lines += [f"- {p} / {w}: `{n}`" for p, w, n in self.uncovered]
        if self.unused:
            lines.append("\nKullanılmayan iddialar: " + ", ".join(self.unused))
        return "\n".join(lines)


def claim_dataset(claim: dict, claims: dict | None = None) -> str:
    if claim.get("dataset"):
        return claim["dataset"]
    for v in claim.get("vars", {}).values():
        if v.get("dataset"):
            return v["dataset"]
        if "claim" in v and claims:
            return claim_dataset(claims[v["claim"]], claims)
    return ""


def check_claim(cid: str, claim: dict, claims: dict | None = None) -> ClaimResult:
    src = claim_dataset(claim, claims)
    if claim.get("kind") in ("assert", "missing", "monotonic"):
        try:
            ok = evaluate(claim, claims) == 1.0
        except Exception as exc:  # noqa: BLE001
            return ClaimResult(cid, claim.get("says", ""), None, False, f"hesaplanamadı: {exc}", src)
        return ClaimResult(cid, claim.get("says", claim.get("expr", "")), 1.0 if ok else 0.0, ok, "" if ok else "ifade yanlış", src)
    shown = str(claim["shown"])
    try:
        actual = evaluate(claim, claims)
    except Exception as exc:  # noqa: BLE001 - reported, not raised
        return ClaimResult(cid, shown, None, False, f"hesaplanamadı: {exc}", src)
    scale = float(claim.get("scale", 1))
    target = float(shown.replace(",", ""))
    got = actual / scale
    tol = 0.5 * 10 ** (-_decimals(shown)) + 1e-9
    if claim.get("approx"):
        tol = max(tol, abs(target) * float(claim.get("approx_pct", 2.5)) / 100)
    if claim.get("floor"):  # e.g. "more than 2,700 times": shown must not exceed data
        ok = got >= target - 1e-9 and got - target < float(claim.get("floor_margin", 0.1)) * max(abs(target), 1)
    else:
        ok = abs(got - target) <= tol
    note = "" if ok else f"veri {got:,.4g} (izin ±{tol:.3g})"
    return ClaimResult(cid, shown, actual, ok, note, src)


def check_project(project: Project) -> Report:
    rep = Report()
    claims = project.claims
    for cid, claim in claims.items():
        rep.results.append(check_claim(cid, claim, claims))
    allowed = {str(k) for k in (project.raw.get("allowed_numbers") or {})}
    covered = set(allowed)
    for c in claims.values():
        if c.get("kind") not in ("assert", "missing", "monotonic"):
            covered.add(str(c["shown"]).replace(",", ""))
        for q in [c, *[v for v in c.get("vars", {}).values() if isinstance(v, dict)]]:
            if "year" in q:
                covered.add(str(q["year"]))
        if c.get("kind") == "first_year" and "from" in c:
            covered.add(str(c["from"]))  # evaluate() verifies the data really starts there
    used: set[str] = set()
    shown_to_ids: dict[str, list[str]] = {}
    for cid, c in claims.items():
        if c.get("kind") not in ("assert", "missing", "monotonic"):
            shown_to_ids.setdefault(str(c["shown"]).replace(",", ""), []).append(cid)
    for piece in project.pieces():
        for seg in piece.segments:
            texts = [("anlatım", seg.say)] + [("ekran", s) for s in visual_strings(seg.visual)]
            for where, text in texts:
                for n in numbers_in(text):
                    if n not in covered:
                        rep.uncovered.append((piece.id, f"{seg.id} {where}", n))
                    used.update(shown_to_ids.get(n, []))
    extra = [("thumbnail", project.raw.get("thumbnail") or {})]
    extra += [(f"{p.id} başlık", {"title": p.title}) for p in project.pieces()]
    extra += [(f"{p.id} açıklama", {"text": p.description}) for p in project.pieces()]
    extra += [("başlık seçenekleri", {"lines": project.raw.get("title_options", [])})]
    for where, obj in extra:
        for text in visual_strings(obj):
            for n in numbers_in(text):
                if n not in covered:
                    rep.uncovered.append(("paket", where, n))
                used.update(shown_to_ids.get(n, []))
    used.update(cid for cid, c in claims.items() if c.get("kind") in ("assert", "missing", "monotonic"))

    def refs(obj):
        if isinstance(obj, dict):
            if isinstance(obj.get("claim"), str):
                used.add(obj["claim"])
            for v in obj.values():
                refs(v)
        elif isinstance(obj, list):
            for v in obj:
                refs(v)
    for piece in project.pieces():
        for seg in piece.segments:
            refs(seg.visual)
    refs(project.raw.get("thumbnail", {}))
    for c in claims.values():
        refs(c.get("vars", {}))
    rep.unused = [cid for cid in claims if cid not in used]
    return rep

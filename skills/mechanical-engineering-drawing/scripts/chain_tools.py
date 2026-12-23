"""Read-only affine tolerance tools. Fractions make decisions before JSON rounding."""

from __future__ import annotations

from dataclasses import dataclass, replace
from fractions import Fraction as Q
from itertools import product
import math
import statistics


def _require(test, msg):
    if not test:
        raise ValueError(msg)


def _fields(x, names, at):
    _require(
        isinstance(x, dict) and all(isinstance(k, str) for k in x), f"{at} 应为对象"
    )
    extra = x.keys() - set(names.split())
    _require(not extra, f"{at} 含未知字段 {sorted(extra)[:3]}")


def _label(x, at):
    _require(
        isinstance(x, str) and x.strip() == x and 0 < len(x) <= 96,
        f"{at} 需要非空短名称",
    )
    return x


def _q(x, at, *, nonneg=False):
    _require(
        type(x) in (float, int) and abs(x) <= 1e12 and (not x or abs(x) >= 1e-12),
        f"{at} 需要有限数字，非零绝对值应在 1e-12 到 1e12 之间",
    )
    _require(not nonneg or x >= 0, f"{at} 不得为负")
    return Q(str(x))


def _flag(d, key):
    x = d.get(key, False)
    _require(type(x) is bool, key + " 应为布尔值")
    return x


def _unit(d):
    v = d.get("unit")
    _require(v in ("mm", "um", "μm", "µm"), "指定 unit 为 mm 或 um，所有长度沿用该单位")
    return "mm" if v == "mm" else "um"


def _limits(d, at):
    lo = _q(d["minimum"], at + ".minimum") if "minimum" in d else None
    hi = _q(d["maximum"], at + ".maximum") if "maximum" in d else None
    _require(lo is None or hi is None or lo <= hi, at + " 上下限颠倒")
    return lo, hi


def _plain(v):
    if isinstance(v, Q):
        return float(v)
    if isinstance(v, dict):
        return {k: _plain(x) for k, x in v.items()}
    if isinstance(v, (list, tuple)):
        return [_plain(x) for x in v]
    if isinstance(v, float):
        _require(math.isfinite(v), "统计结果超出数值范围")
    return v


def _result(unit, status, notes, **kw):
    return _plain(dict(unit=unit, status=status, needs_review=True, notes=notes, **kw))


@dataclass(frozen=True)
class Band:
    nominal: Q
    lower: Q
    upper: Q
    shared: bool

    def info(self):
        return dict(
            nominal=self.nominal, lower=self.lower, upper=self.upper, shared=self.shared
        )


def _band(d, n, shared, at):
    if "minus" in d or "plus" in d:
        _require("lower" not in d and "upper" not in d, f"{at} 不得混用两种带宽表达")
        lo = n - _q(d.get("minus"), at + ".minus", nonneg=True)
        hi = n + _q(d.get("plus"), at + ".plus", nonneg=True)
    else:
        lo = _q(d.get("lower"), at + ".lower")
        hi = _q(d.get("upper"), at + ".upper")
        _require(lo <= hi, f"{at} 区间颠倒")
    return Band(n, lo, hi, shared)


@dataclass(frozen=True)
class Chain:
    name: str
    terms: dict[str, Q]
    offset: Q
    minimum: Q | None
    maximum: Q | None
    spread_max: Q | None
    strict_min: bool
    strict_max: bool
    guard: Q

    def evaluate(self, bands, explain=True):
        lo = hi = nom = self.offset
        span = Q(0)
        parts = []
        for key, a in self.terms.items():
            b = bands[key]
            x, y = sorted((a * b.lower, a * b.upper))
            lo += x
            hi += y
            nom += a * b.nominal
            if not b.shared:
                span += y - x
            if explain:
                parts.append(
                    dict(
                        variable=key,
                        coefficient=a,
                        contribution=[x, y],
                        at_minimum=b.lower if a > 0 else b.upper,
                        at_maximum=b.upper if a > 0 else b.lower,
                        spread_contribution=0 if b.shared else y - x,
                    )
                )
        margins = {}
        if self.minimum is not None:
            margins["minimum"] = lo - self.minimum - self.guard
        if self.maximum is not None:
            margins["maximum"] = self.maximum - self.guard - hi
        if self.spread_max is not None:
            margins["spread_max"] = self.spread_max - span
        bad = [k for k, v in margins.items() if v < 0 or (v == 0 and self.strict(k))]
        row = dict(
            id=self.name,
            nominal=nom,
            lower=lo,
            upper=hi,
            spread_bound=span,
            margins=margins,
            violations=bad,
            status="conflict" if bad else ("within" if margins else "unbounded"),
        )
        if explain:
            row.update(
                terms=parts,
                minimum=self.minimum,
                maximum=self.maximum,
                spread_max=self.spread_max,
                guard=self.guard,
                strict_min=self.strict_min,
                strict_max=self.strict_max,
            )
        return row

    def strict(self, key):
        return (key == "minimum" and self.strict_min) or (
            key == "maximum" and self.strict_max
        )


def _model(data, extra="", *, constrained=False):
    _fields(data, "unit variables chains " + extra, "data")
    unit = _unit(data)
    vs, cs = data.get("variables"), data.get("chains")
    _require(isinstance(vs, dict) and 1 <= len(vs) <= 128, "需要 1～128 个变量")
    _require(isinstance(cs, list) and 1 <= len(cs) <= 128, "需要 1～128 条尺寸链")
    bands, chains, names, used = {}, [], set(), set()
    for k, v in vs.items():
        _label(k, "变量")
        _fields(v, "nominal minus plus lower upper shared", k)
        bands[k] = _band(v, _q(v.get("nominal"), k + ".nominal"), _flag(v, "shared"), k)
    for d in cs:
        _fields(
            d,
            "id offset terms minimum maximum spread_max strict_min strict_max guard",
            "chain",
        )
        name = _label(d.get("id"), "chain.id")
        _require(name not in names, "重复尺寸链 " + name)
        names.add(name)
        t = d.get("terms")
        _require(
            isinstance(t, dict) and t and t.keys() <= bands.keys(),
            name + " 项缺失或变量名错误",
        )
        terms = {k: _q(a, name + ".terms." + k) for k, a in t.items()}
        _require(all(terms.values()), "请合并重复项，删除系数为零的项")
        used.update(t)
        lo, hi = _limits(d, name)
        spread = (
            _q(d["spread_max"], name + ".spread_max", nonneg=True)
            if "spread_max" in d
            else None
        )
        sm, sx = _flag(d, "strict_min"), _flag(d, "strict_max")
        guard = _q(d.get("guard", 0), name + ".guard", nonneg=True)
        _require(
            (lo is not None or not sm) and (hi is not None or not sx),
            "严格边界缺对应限值",
        )
        if lo is None and hi is None:
            _require(
                not guard and (not constrained or spread is not None),
                name + " 缺少功能限值",
            )
        chains.append(
            Chain(
                name,
                terms,
                _q(d.get("offset", 0), name + ".offset"),
                lo,
                hi,
                spread,
                sm,
                sx,
                guard,
            )
        )
    _require(
        not (bands.keys() - used), f"存在未用变量 {sorted(bands.keys() - used)[:4]}"
    )
    return unit, bands, chains


def _stats(stat, bands, chains):
    _fields(stat, "source independent_sigma means paired_samples", "statistics")
    source = _label(stat.get("source"), "统计来源")
    if "paired_samples" in stat:
        _require(
            not ("independent_sigma" in stat or "means" in stat),
            "配对样本与独立模型不可混用",
        )
        obs = stat["paired_samples"]
        _require(
            isinstance(obs, list)
            and 2 <= len(obs) <= 10000
            and len(obs) * sum(len(c.terms) for c in chains) <= 250000,
            "配对样本数量不合要求或计算量过大",
        )
        _require(
            all(isinstance(r, dict) and r.keys() == bands.keys() for r in obs),
            "每个配对样本必须同时包含所有且仅有定义的变量",
        )
        rows = [{k: _q(v, k) for k, v in r.items()} for r in obs]
        for c in chains:
            ys = [c.offset + sum(a * r[k] for k, a in c.terms.items()) for r in rows]
            yield dict(
                id=c.name,
                method="paired_sample",
                source=source,
                n=len(ys),
                mean=statistics.mean(ys),
                sigma=statistics.stdev(ys),
                observed=[min(ys), max(ys)],
            )
    else:
        sd = stat.get("independent_sigma")
        means = stat.get("means")
        _require(
            isinstance(sd, dict) and sd.keys() == bands.keys(),
            "须列出每一项的独立标准差",
        )
        _require(
            means is None or isinstance(means, dict) and means.keys() == bands.keys(),
            "提供均值时须覆盖所有变量",
        )
        sd = {k: _q(v, k + ".sigma", nonneg=True) for k, v in sd.items()}
        if means is not None:
            means = {k: _q(v, k + ".mean") for k, v in means.items()}
        for c in chains:
            mean = (
                None
                if means is None
                else c.offset + sum(a * means[k] for k, a in c.terms.items())
            )
            sigma = math.sqrt(sum((a * sd[k]) ** 2 for k, a in c.terms.items()))
            yield dict(
                id=c.name,
                method="independent_rss",
                source=source,
                sigma=sigma,
                mean=mean,
            )


def _window(data, bands, chains):
    """Intersect the robust feasible set for one process centre, including open boundaries."""
    key = _label(data["solve_for"], "solve_for")
    _require(key in bands, "待求变量不在尺寸链中")
    delta = _q(data.get("solve_margin", 0), "solve_margin", nonneg=True)
    b = bands[key]
    bounds = {
        "lower": [(b.lower + delta, False, None)],
        "upper": [(b.upper - delta, False, None)],
    }
    fixed_conflicts = []
    # At target x the two chain extremes both shift by coefficient*x.
    zero = bands.copy()
    zero[key] = replace(b, nominal=Q(0), lower=-delta, upper=delta)
    for c in chains:
        row = c.evaluate(zero, False)
        gain = c.terms.get(key, 0)
        for side, margin in row["margins"].items():
            slope = gain if side == "minimum" else -gain if side == "maximum" else 0
            if not slope:
                if side in row["violations"]:
                    fixed_conflicts.append(dict(id=c.name, side=side))
                continue
            bounds["lower" if slope > 0 else "upper"].append(
                (-margin / slope, c.strict(side), c.name)
            )
    lo, hi = max(t[0] for t in bounds["lower"]), min(t[0] for t in bounds["upper"])
    open_lo, open_hi = [
        any(t[1] and t[0] == limit for t in bounds[k])
        for k, limit in [("lower", lo), ("upper", hi)]
    ]
    empty = bool(fixed_conflicts) or hi < lo or (hi == lo and (open_lo or open_hi))
    return dict(
        variable=key,
        margin=delta,
        status="infeasible" if empty else "candidate",
        limits=None if empty else [lo, hi],
        required_lower=lo,
        required_upper=hi,
        lower_open=open_lo,
        upper_open=open_hi,
        fixed_conflicts=fixed_conflicts,
        lower_from=[t[2] for t in bounds["lower"] if t[0] == lo],
        upper_from=[t[2] for t in bounds["upper"] if t[0] == hi],
    )


_SCOPE = "只评价给定仿射关系及其区间。极差上界按同名位置可分别取相反极限计算，共模偏移只从组内极差抵消。"


def tolerance_stack(data: dict) -> dict:
    """Check signed linear limits, margins and repeat spreads. Optional paired observations or independent sigmas."""
    unit, bands, chains = _model(data, "statistics solve_for solve_margin")
    _require(
        "solve_margin" not in data or "solve_for" in data, "solve_margin 缺少 solve_for"
    )
    rows = [c.evaluate(bands) for c in chains]
    st = (
        "conflict"
        if any(r["violations"] for r in rows)
        else ("review" if any(not r["margins"] for r in rows) else "within")
    )
    stats = (
        list(_stats(data["statistics"], bands, chains))
        if "statistics" in data
        else None
    )
    notes = [_SCOPE, "极限组合仅用于设计筛查。联立检验、空间形位误差和工序相关性另核。"]
    if stats is None:
        notes.append("未提供统计输入，未推断标准差和良率。")
    else:
        notes.append(
            "统计结果只反映所给数据或独立假设。保留完整极限检查，不外推合格率。"
        )
    window = _window(data, bands, chains) if "solve_for" in data else None
    if window is not None:
        notes.append(
            "window 只反求一个共同工艺中心，其他输入仍按原极限。边界来源中 null 指原带。顶层结论仍对应未调整前公差。"
        )
    return _result(unit, st, notes, chains=rows, statistics=stats, window=window)


def _checked(bands, chains, vary):
    relevant = {
        k
        for c in chains
        for k in c.terms
        if c.minimum is not None or c.maximum is not None or not bands[k].shared
    }
    _require(
        isinstance(vary, dict) and vary and vary.keys() <= relevant,
        "仅能调整参与有效约束的已知变量",
    )


def _summarize(rows):
    return [(r["id"], k, v) for r in rows for k, v in r["margins"].items()]


def tolerance_allocator(data: dict) -> dict:
    """Allocate bounded deviations across multiple chains by weighted progressive filling, snapping inward."""
    unit, bands, chains = _model(data, "vary step", constrained=True)
    step = _q(data.get("step"), "step")
    _require(step > 0, "step 须为正数")
    vary = data.get("vary")
    _checked(bands, chains, vary)
    _require(
        len(vary) <= 24 and sum(len(c.terms) for c in chains) <= 512,
        "单次最多分配 24 个变量，512 个系数",
    )
    base = bands.copy()
    # Each group expands either one side or both sides of a band. Rates
    # are dimensionless fractions of the requested expandable allowance.
    gains = {}
    for k, v in vary.items():
        _fields(v, "minus_floor plus_floor weight split", k)
        weight = _q(v.get("weight", 1), k + ".weight")
        _require(weight > 0, "权重必须为正")
        b = bands[k]
        lo = b.nominal - _q(v.get("minus_floor", 0), k + ".minus_floor", nonneg=True)
        hi = b.nominal + _q(v.get("plus_floor", 0), k + ".plus_floor", nonneg=True)
        _require(
            b.lower <= lo <= hi <= b.upper, k + " 下限带超出申请带，或申请带不含名义值"
        )
        base[k] = replace(b, lower=lo, upper=hi)
        low, high = lo - b.lower, b.upper - hi
        if _flag(v, "split"):
            if low:
                gains[(k, "minus")] = (low, Q(0), weight)
            if high:
                gains[(k, "plus")] = (Q(0), high, weight)
        elif low or high:
            gains[(k, "linked")] = (low, high, weight)
    floor_rows = [c.evaluate(base) for c in chains]
    if any(r["violations"] for r in floor_rows):
        return _result(
            unit,
            "infeasible",
            [_SCOPE, "工艺下限或固定项已超限，当前条件下放宽任何一项都不能消除冲突。"],
            bands=None,
            floor_chains=floor_rows,
        )
    # Worst-case slack is affine in each width. Expanding never improves a bound.
    residual = {(n, k): v for n, k, v in _summarize(floor_rows)}
    strict = {
        (c.name, k) for c in chains for k in ("minimum", "maximum") if c.strict(k)
    }
    load = {key: {} for key in residual}
    for g, (dl, dh, _) in gains.items():
        b = base[g[0]]
        probe = dict(base)
        probe[g[0]] = replace(b, lower=b.lower - dl, upper=b.upper + dh)
        for n, k, m in _summarize(c.evaluate(probe, False) for c in chains):
            loss = residual[(n, k)] - m
            if loss:
                load[(n, k)][g] = loss
    active = set(gains)
    growth = dict.fromkeys(gains, Q(0))
    while active:
        rates = {
            key: sum(a * gains[g][2] for g, a in use.items() if g in active)
            for key, use in load.items()
        }
        dt = min((1 - growth[g]) / gains[g][2] for g in active)
        for k, rate in rates.items():
            if rate:
                dt = min(dt, residual[k] / rate)
        for g in active:
            growth[g] += dt * gains[g][2]
        locked = {g for g in active if growth[g] >= 1}
        for k, rate in rates.items():
            residual[k] -= dt * rate
            if residual[k] == 0:
                locked.update(load[k])
        _require(active & locked, "分配无法继续")
        active.difference_update(locked)
    expanded = base.copy()
    for g, (dl, dh, _) in gains.items():
        # At a strict boundary take one step back for exact grid hits.
        exclude = any(
            k in strict and not residual[k] and g in use for k, use in load.items()
        )

        def snap(z):
            q = z * growth[g] / step
            steps = math.ceil(q) - 1 if exclude else math.floor(q)
            return max(steps, 0) * step

        b = expanded[g[0]]
        expanded[g[0]] = replace(b, lower=b.lower - snap(dl), upper=b.upper + snap(dh))
    rows = [c.evaluate(expanded) for c in chains]
    _require(not any(r["violations"] for r in rows), "分配复核失败")
    notes = [
        _SCOPE,
        "按剩余可扩带宽的比例加权逐步分配，触及任一边界即冻结参与项。以工艺下限为网格起点向内取整，未做成本最优声明。",
    ]
    return _result(
        unit,
        "candidate",
        notes,
        step=step,
        binding_before_snap=[
            dict(id=n, side=k) for (n, k), v in residual.items() if v == 0
        ],
        bands={k: v.info() for k, v in expanded.items()},
        chains=rows,
    )


def tolerance_optimizer(data: dict) -> dict:
    """Enumerate discrete band combinations and rank by user-supplied additive cost, or report feasible options."""
    unit, bands, chains = _model(
        data, "choices cost_unit cost_source top", constrained=True
    )
    choices = data.get("choices")
    _checked(bands, chains, choices)
    top = data.get("top", 8)
    _require(type(top) is int and 1 <= top <= 50, "top 范围 1～50")
    options = {}
    costs = set()
    for k, items in choices.items():
        _require(
            isinstance(items, list) and 1 <= len(items) <= 100,
            k + " 需有 1～100 个候选",
        )
        options[k] = {}
        for it in items:
            _fields(it, "label minus plus lower upper cost", k)
            label = _label(it.get("label"), "label")
            _require(label not in options[k], k + " 选项重名")
            b = bands[k]
            alt = _band(it, b.nominal, b.shared, k)
            cost = _q(it["cost"], k + ".cost", nonneg=True) if "cost" in it else None
            options[k][label] = (alt, cost)
            costs.add(cost is not None)
    _require(len(costs) == 1, "成本必须全部提供或全部省略")
    priced = True in costs
    if priced:
        _label(data.get("cost_unit"), "成本单位")
        _label(data.get("cost_source"), "成本来源")
    else:
        _require("cost_unit" not in data and "cost_source" not in data, "缺少候选成本")
    n = math.prod(map(len, options.values()))
    _require(
        n <= 10000 and n * sum(len(c.terms) for c in chains) <= 160000,
        "候选组合过多，请分组或缩小搜索范围",
    )
    matches, rejected_count = [], {}

    def pick(labels):
        return {k: options[k][v][0] for k, v in labels.items()}

    for labels in product(*options.values()):
        sel = dict(zip(options, labels))
        rows = [c.evaluate(bands | pick(sel), False) for c in chains]
        failed = False
        for row in rows:
            if row["violations"]:
                key = row["id"]
                rejected_count[key] = rejected_count.get(key, 0) + 1
                failed = True
        if failed:
            continue
        min_margin = min(v for _, _, v in _summarize(rows))
        cost = sum(options[k][v][1] for k, v in sel.items()) if priced else None
        matches.append(dict(labels=sel, cost=cost, min_margin=min_margin))
    matches.sort(key=lambda m: (m["cost"] or 0, -m["min_margin"]))
    best = matches[0] if matches else None
    decision = (bands | pick(best["labels"])) if best else None
    note = (
        "在给定候选内最小化输入成本之和。同价时优先最小尺寸储备较大的方案。"
        if priced
        else "未提供报价，按最小尺寸储备降序列出可行候选，未作成本排序。"
    )
    return _result(
        unit,
        ("candidate" if priced else "feasible_unpriced") if best else "infeasible",
        [_SCOPE, note, "各链被拒绝的组合可重叠。首选只针对已录入约束。"],
        combinations=n,
        feasible_count=len(matches),
        rejected_by_chain=rejected_count,
        cost_unit=data.get("cost_unit"),
        cost_source=data.get("cost_source"),
        ranked=matches[:top],
        bands={k: v.info() for k, v in decision.items()} if best else None,
        chains=[c.evaluate(decision) for c in chains] if best else [],
    )


def process_capability(data: dict) -> dict:
    """Evaluate measured intervals with guard bands and estimate capability only from supplied observations."""
    _fields(
        data,
        "unit minimum maximum samples source expanded_uncertainty required_cpk stable normal independent",
        "data",
    )
    unit = _unit(data)
    lo, hi = _limits(data, "spec")
    _require(
        (lo is not None or hi is not None) and lo != hi,
        "至少给出一个有效限值，双侧要求带宽为正",
    )
    vals = data.get("samples", [])
    _require(
        isinstance(vals, list) and len(vals) <= 20000, "samples 为最多 20000 项实测读数"
    )
    x = [_q(v, "sample") for v in vals]
    n = len(x)
    source = _label(data["source"], "source") if "source" in data else None
    target = (
        _q(data["required_cpk"], "required_cpk", nonneg=True)
        if "required_cpk" in data
        else None
    )
    u = (
        _q(data["expanded_uncertainty"], "expanded_uncertainty", nonneg=True)
        if "expanded_uncertainty" in data
        else None
    )
    assumptions = {key: _flag(data, key) for key in ("stable", "independent", "normal")}
    notes = [
        "每个读数的扩展不确定度区间须完全在规格内才列为区间内，完全在规格外列为区间外，跨界时待判。假定同法同一扩展不确定度。"
    ]
    a, b = (
        lo + u if lo is not None and u is not None else None,
        hi - u if hi is not None and u is not None else None,
    )
    empty = a is not None and b is not None and a > b
    counts = {"inside": 0, "outside": 0, "undecided": 0, "not_evaluated": 0}
    review = []
    for i, v in enumerate(x, 1):
        if u is None:
            key = "not_evaluated"
        elif (lo is not None and v + u < lo) or (hi is not None and v - u > hi):
            key = "outside"
        elif (a is None or v >= a) and (b is None or v <= b):
            key = "inside"
        else:
            key = "undecided"
        counts[key] += 1
        if key in ("undecided", "outside") and len(review) < 50:
            review.append(dict(index=i, value=v, classification=key))
    if empty:
        notes.append("不确定度保护带已超过规格宽度，按本区间规则没有可判区间内的读数。")
    if u is None:
        notes.append("未给扩展不确定度，跳过测量判定。")
    if not source:
        notes.append("样本来源未标明。")
    if n < 50:
        notes.append("样本少于 50 个，只作探索性试算。此数量为程序提示值。")
    if not all(assumptions.values()):
        notes.append("稳定性、独立性或正态性未经输入确认，不据样本指数认定过程能力。")
    if target is None:
        notes.append("未指定目标能力指数。")
    mean = statistics.mean(x) if n else None
    sd = statistics.stdev(x) if n >= 2 else None

    def indices(left, right):
        if not sd:
            return None
        cl = float(mean - left) / (3 * sd) if left is not None else None
        cu = float(right - mean) / (3 * sd) if right is not None else None
        cp = (
            float(right - left) / (6 * sd)
            if left is not None and right is not None
            else None
        )
        return dict(
            cp=cp, cpl=cl, cpu=cu, cpk=min(v for v in (cl, cu) if v is not None)
        )

    sample = indices(lo, hi)
    guarded = indices(a, b) if u is not None and not empty else None
    notes.append(
        "采用整组样本标准差 n−1。只有稳定独立同分布单一过程时才解释为能力估计。保护带重算用于工艺控制比较，不替代原规格。"
    )
    if not sd:
        notes.append("有效样本不足或未观察到离散，不估计能力指数。")
    candidate = (
        sample is not None
        and n >= 50
        and all(assumptions.values())
        and target is not None
        and source
    )
    if counts["outside"]:
        status = "outside"
    elif empty:
        status = "no_guarded_interval"
    elif not n:
        status = "no_data"
    elif not candidate or guarded is None or counts["undecided"]:
        status = "review"
    else:
        status = "below_target" if guarded["cpk"] < float(target) else "candidate"
    return _result(
        unit,
        status,
        notes,
        source=source,
        n=n,
        assumptions=assumptions,
        mean=mean,
        observed=[min(x), max(x)] if n else None,
        sample_sd=sd,
        required_cpk=target,
        specification=[lo, hi],
        expanded_uncertainty=u,
        guarded_limits=None if empty or u is None else [a, b],
        counts=counts,
        flagged_first_50=review,
        sample_indices=sample,
        guarded_indices=guarded,
    )

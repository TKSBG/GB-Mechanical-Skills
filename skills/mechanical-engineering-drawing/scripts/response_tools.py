"""Read-only finite differences on supplied cases. No FEA is executed."""

import math


def check(ok, msg):
    if not ok:
        raise ValueError(msg)


def finite(x):
    try:
        check(type(x) in (int, float) and math.isfinite(x), "Expected a finite number")
    except OverflowError as exc:
        raise ValueError("Number exceeds floating point range") from exc
    return x


def _name(x):
    return type(x) is str and x and x == x.strip()


def _validate_case(case, ids, *, baseline=False):
    check(
        type(case) is dict
        and {"inputs", "outputs"} <= case.keys() <= {"id", "inputs", "outputs"},
        "每个工况须包含 inputs 和 outputs，另可指定基准工况 id",
    )
    if not baseline or "id" in case:
        key = case.get("id")
        check(_name(key) and key not in ids, "工况 id 须为唯一的非空名称")
        ids.add(key)
    for field in ("inputs", "outputs"):
        values = case[field]
        check(type(values) is dict and 1 <= len(values) <= 80, "检查工况变量与响应数量")
        for key, value in values.items():
            check(_name(key), "变量和响应须有名称")
            finite(value)


def fea_sensitivity(data):
    check(
        type(data) is dict
        and {"baseline", "runs"} <= data.keys() <= {"baseline", "runs", "limits"},
        "须指定 baseline 和 runs，可选 limits，不接受其他字段",
    )
    base = data["baseline"]
    ids = set()
    _validate_case(base, ids, baseline=True)
    xs = base["inputs"]
    ys = base["outputs"]
    runs = data["runs"]
    check(type(runs) is list and 1 <= len(runs) <= 1000, "检查仿真样本数量")
    lim = data.get("limits", {})
    check(type(lim) is dict and lim.keys() <= ys.keys(), "限值名称和响应名不符")
    for bounds in lim.values():
        check(type(bounds) is list and len(bounds) == 2, "限值须为上下限数对")
        a, b = bounds
        check(a is not None or b is not None, "需要具体限值")
        if a is not None:
            finite(a)
        if b is not None:
            finite(b)
        check(a is None or b is None or a <= b, "限值次序错误")

    def compare(r):
        issues = []
        for k, (a, b) in lim.items():
            y = r["outputs"][k]
            if (a is not None and y < a) or (b is not None and y > b):
                issues.append(k)
        return issues

    out = []
    individual = set()
    risks = compare(base)
    for r in runs:
        _validate_case(r, ids)
        check(
            set(xs) == set(r["inputs"]) and set(ys) == set(r["outputs"]),
            "变量和响应必须同名同单位",
        )
        dx = {
            k: finite(r["inputs"][k] - v) for k, v in xs.items() if r["inputs"][k] != v
        }
        check(all(dx.values()), "扰动小于当前数值精度")
        dy = {k: finite(r["outputs"][k] - v) for k, v in ys.items()}
        note = compare(r)
        row = dict(case=r["id"], delta=dx, response_change=dy, violations=note)
        if len(dx) == 1:
            k, v = next(iter(dx.items()))
            individual.add(k)
            row.update(
                kind="one_factor",
                parameter=k,
                slope={t: finite(z / v) for t, z in dy.items()},
            )
        elif dx:
            k, v = max(dx.items(), key=lambda item: abs(item[1]))
            row.update(
                kind="coupled",
                per_change_of=k,
                direction={t: finite(z / v) for t, z in dx.items()},
                path_slope={t: finite(z / v) for t, z in dy.items()},
            )
        else:
            row["kind"] = "repeat"
        out.append(row)
    return dict(
        status="exceeds" if risks or any(r["violations"] for r in out) else "review",
        release=False,
        baseline_violations=risks,
        rows=out,
        unidentified=sorted(set(xs) - individual),
        scope="有限差分只对实际扰动路径有效。未估计绝对误差、未运行新有限元，不能以此自动签发。",
    )

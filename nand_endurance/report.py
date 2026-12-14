"""Markdown report builder with inline SVG charts."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Sequence

from . import dataset, svg

__all__ = ["build"]


def _table(headers: Sequence[str], rows: Sequence[Sequence[Any]]) -> List[str]:
    lines = ["| " + " | ".join(headers) + " |"]
    lines.append("| " + " | ".join("---" for _ in headers) + " |")
    for row in rows:
        lines.append("| " + " | ".join(str(cell) for cell in row) + " |")
    return lines


def _sci(value: Any) -> str:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return str(value)
    if number == 0:
        return "0"
    return f"{number:.3e}"


def build(
    processed_dir: str | Path = "data/processed",
    out_dir: str | Path = "results",
    title: str = "NAND 闪存耐久性分析报告",
) -> Path:
    """Read the processed datasets and render ``report.md`` plus charts."""
    processed = Path(processed_dir)
    out = dataset.ensure_dir(out_dir)
    charts = dataset.ensure_dir(out / "charts")

    endurance_rows = dataset.read_csv(processed / "endurance_sweep.csv")
    retention_rows = dataset.read_csv(processed / "retention_sweep.csv")
    disturb_rows = dataset.read_csv(processed / "disturb_sweep.csv")
    wear_rows = dataset.read_csv(processed / "wear_level.csv")
    summary: Dict[str, Any] = json.loads(
        (processed / "summary.json").read_text(encoding="utf-8")
    )
    wear_summary: Dict[str, Any] = json.loads(
        (processed / "wear_summary.json").read_text(encoding="utf-8")
    )

    endurance_rows.sort(key=lambda row: int(row["cycles"]))
    cycles = [int(row["cycles"]) for row in endurance_rows]
    base = [float(row["rber"]) for row in endurance_rows]
    with_ret = [b + float(row["retention_rber"]) for b, row in zip(base, endurance_rows)]
    with_dist = [b + float(row["disturb_rber"]) for b, row in zip(base, endurance_rows)]
    failure = [float(row["codeword_failure_probability"]) for row in endurance_rows]
    bad_blocks = [int(row["bad_blocks"]) for row in endurance_rows]

    chart_cycles = svg.line_chart(
        [
            {"label": "RBER (P/E only)", "points": list(zip(cycles, base))},
            {"label": "+ retention", "points": list(zip(cycles, with_ret))},
            {"label": "+ read disturb", "points": list(zip(cycles, with_dist))},
        ],
        charts / "rber_vs_cycles.svg",
        "RBER vs P/E cycles",
        "P/E cycles",
        "RBER",
        logy=True,
    )
    failure_chart = charts / "codeword_failure_vs_cycles.svg"
    if any(value > 0 for value in failure):
        svg.line_chart(
            [{"label": "P(codeword failure)", "points": list(zip(cycles, failure))}],
            failure_chart,
            "Codeword failure probability vs P/E cycles",
            "P/E cycles",
            "probability",
            logy=True,
        )
        failure_block = [f"![Codeword failure](charts/{failure_chart.name})", ""]
    else:
        failure_block = ["（码字失效概率低于双精度可表示范围，未绘制曲线）", ""]

    by_temp: Dict[str, List[tuple]] = {}
    for row in retention_rows:
        by_temp.setdefault(row["temperature_c"], []).append(
            (float(row["hours"]), float(row["rber"]))
        )
    chart_retention = svg.line_chart(
        [
            {"label": f"{temp} °C", "points": sorted(points)}
            for temp, points in sorted(by_temp.items(), key=lambda item: float(item[0]))
        ],
        charts / "retention_vs_hours.svg",
        "Retention loss vs bake time",
        "bake time (h)",
        "RBER",
        logy=True,
    )

    chart_disturb = svg.line_chart(
        [
            {
                "label": "read disturb",
                "points": [(float(row["reads"]), float(row["rber"])) for row in disturb_rows],
            }
        ],
        charts / "disturb_vs_reads.svg",
        "Read-disturb RBER vs read count",
        "read operations",
        "RBER",
    )

    policies = sorted(wear_summary.keys())
    chart_wear = svg.bar_chart(
        [float(wear_summary[name]["max"]) for name in policies],
        policies,
        charts / "wear_max_erase.svg",
        "Worst-block erase count per wear-levelling policy",
        "policy",
        "max erase count",
    )

    device = summary["device"]
    limits = summary["limits"]
    points = summary["points"]
    rated = int(device["rated_pe_cycles"])
    limit_cycles = limits.get("cycles_to_limit")
    rated_rber = points.get("rber_at_rated_cycles") or 0.0
    worst_rber = rated_rber + (points.get("retention_rber") or 0.0) + (
        points.get("disturb_rber") or 0.0
    )
    limit_rber = limits.get("ecc_limit_rber") or 0.0
    worst_ratio = (worst_rber / limit_rber) if limit_rber else 0.0
    worst_note = (
        f"叠加保持 + 读干扰后 {_sci(worst_rber)}，为 ECC 上限的 {worst_ratio * 100:.0f}%"
        + ("，已超限" if worst_ratio > 1.0 else "，仍在余量内")
    )

    if limit_cycles is None:
        verdict = f"通过：在 {max(cycles)} P/E 内未触及 ECC 上限"
    elif int(limit_cycles) >= rated:
        verdict = f"通过：ECC 上限约出现在 {limit_cycles} P/E，高于标称 {rated}"
    elif int(limit_cycles) >= rated * 0.7:
        verdict = f"预警：ECC 上限约出现在 {limit_cycles} P/E，低于标称 {rated}"
    else:
        verdict = f"失败：ECC 上限约出现在 {limit_cycles} P/E，远低于标称 {rated}"

    worst_verdict = (
        "预警：标称循环叠加高温保持与高读负载后超出 ECC 上限，"
        "需限制保存温度、缩短刷新周期或提高 ECC 余量"
        if limit_rber and worst_rber > limit_rber
        else "通过：最坏情况组合仍在 ECC 余量内"
    )

    lines: List[str] = [
        f"# {title}",
        "",
        f"生成时间：{datetime.now(timezone.utc).astimezone().strftime('%Y-%m-%d %H:%M %Z')}  ",
        "数据来源：`data/processed/`（由 `python -m nand_endurance simulate` 生成）",
        "",
        "## 1. 器件与配置",
        "",
    ]
    lines += _table(
        ["参数", "值"],
        [
            ["器件", device["name"]],
            ["页大小", f"{device['page_size_bytes']} B"],
            ["页/块", device["pages_per_block"]],
            ["块数", device["blocks"]],
            ["原始容量", f"{device['raw_capacity_gib']} GiB"],
            ["码字长度", f"{device['codeword_bits']} bit"],
            ["ECC 纠错能力", f"{device['ecc_correctable_bits']} bit"],
            ["标称 P/E", rated],
        ],
    )

    lines += [
        "",
        "## 2. 关键结论",
        "",
        f"- **判定（P/E 循环）**：{verdict}",
        f"- **判定（最坏情况）**：{worst_verdict}",
        f"- 全新器件 RBER：{_sci(device['fresh_rber'])}",
        f"- 标称循环点 RBER：{_sci(points.get('rber_at_rated_cycles'))}",
        f"- ECC 上限 RBER（P_fail ≤ 1e-3）：{_sci(limits['ecc_limit_rber'])}",
        f"- 标称循环点预计坏块：{points.get('bad_blocks_at_rated')} / {device['blocks']}",
        f"- 保持应力（85 °C / 168 h）叠加 RBER：{_sci(points.get('retention_rber'))}",
        f"- 读干扰（5e6 次读）叠加 RBER：{_sci(points.get('disturb_rber'))}",
        f"- 最坏情况（标称循环 + 保持 + 读干扰）：{worst_note}",
        "",
        "## 3. P/E 循环",
        "",
        f"![RBER vs cycles](charts/{chart_cycles.name})",
        "",
        *failure_block,
    ]
    lines += _table(
        ["cycles", "RBER", "P_fail", "坏块"],
        [
            [cycle, _sci(rber_value), _sci(fail), bad]
            for cycle, rber_value, fail, bad in zip(cycles, base, failure, bad_blocks)
        ],
    )

    lines += [
        "",
        "## 4. 数据保持",
        "",
        f"![Retention](charts/{chart_retention.name})",
        "",
    ]
    lines += _table(
        ["温度 (°C)", "时间 (h)", "加速因子", "RBER"],
        [
            [row["temperature_c"], row["hours"], row["acceleration"], _sci(row["rber"])]
            for row in sorted(
                retention_rows, key=lambda r: (float(r["temperature_c"]), float(r["hours"]))
            )
        ],
    )

    lines += [
        "",
        "## 5. 读干扰",
        "",
        f"![Read disturb](charts/{chart_disturb.name})",
        "",
    ]
    lines += _table(
        ["读次数", "RBER", "增量"],
        [[row["reads"], _sci(row["rber"]), _sci(row["increment"])] for row in disturb_rows],
    )

    lines += [
        "",
        "## 6. 磨损均衡",
        "",
        f"![Wear](charts/{chart_wear.name})",
        "",
    ]
    lines += _table(
        ["策略", "均值", "最大", "P95", "Gini", "最大/均值", "涉及块数", "是否在标称内"],
        [
            [
                wear_summary[name]["policy"],
                wear_summary[name]["mean"],
                wear_summary[name]["max"],
                wear_summary[name]["p95"],
                wear_summary[name]["gini"],
                wear_summary[name]["max_over_mean"],
                wear_summary[name].get("active_blocks", "-"),
                "是" if wear_summary[name]["within_rated"] else "否",
            ]
            for name in policies
        ],
    )
    total_writes = sum(int(row["erase_count"]) for row in wear_rows)
    lines += [
        "",
        f"共模拟 {len(wear_rows)} 条块级记录、{total_writes} 次块擦除；"
        "`max_over_mean` 越接近 1 说明策略越均衡。",
        "",
        "## 7. 参数标定",
        "",
    ]

    fit_path = processed / "fit.json"
    if fit_path.exists():
        fit = json.loads(fit_path.read_text(encoding="utf-8"))
        lines += [
            f"来自 `{fit.get('measurements', '?')}`，共 {fit.get('points', '?')} 个循环节点：",
            "",
            f"- `wear_scale = {fit.get('wear_scale')}`、`beta = {fit.get('beta')}`",
            f"- 对数域 RMSE `{fit.get('log_rmse')}`（> 0.1 说明模型与数据存在系统性偏差）",
        ]
    else:
        lines += [
            "尚未生成 `fit.json`。运行 `python -m nand_endurance fit` "
            "用实测数据反解 `wear_scale` / `beta`。"
        ]

    lines += [
        "",
        "## 8. 后续动作",
        "",
        "1. 用 `python -m nand_endurance fit` 的结果替换 `configs/experiment.json` 中的 "
        "`fresh_rber`、`wear_scale`、`beta`，再重跑 `all`。",
        "2. 补测关键循环点的 5 样本，验证 `P_fail` 的置信区间。",
        "3. 若判定为预警，评估 LDPC 软判决或减少有效容量（提高 OPS）。",
        "4. 把 `results/` 下的图表与结论同步到 `docs/experiment-log.md`。",
        "",
    ]

    target = out / "report.md"
    target.write_text("\n".join(lines), encoding="utf-8")
    return target

# 实验记录

按时间倒序记录每次跑批的配置与结论，便于回溯结论来自哪次运行。

## 2026-12-14 · 默认配置基线

- 配置：`configs/experiment.json`（`wear_scale=1200`、`beta=1.5`、`fresh_rber=8e-4`）
- 命令：`python -m nand_endurance all`
- 结果：
  - ECC 上限 RBER `2.935e-03`（`P_fail ≤ 1e-3`，码字 8192 bit / 纠 40 bit）
  - 上限出现在约 **3290 P/E**，标称 1500 P/E → 循环判定通过
  - 标称点 RBER `1.845e-03`，坏块 `437 / 43680`
  - 最坏情况（标称循环 + 85 °C/168 h 保持 + 5e6 次读）`5.053e-03`，超限 172% → 预警
- 产物：`data/processed/*.csv`、`data/processed/summary.json`、`results/report.md`、
  `results/charts/*.svg`

## 2026-12-14 · 样例数据标定

- 命令：`python -m nand_endurance fit --measurements data/raw/pe_cycle_sample.csv`
- 结果：`wear_scale=1122.0`、`beta=1.4`、`log_rmse=0.035`（真值 1200 / 1.5，噪声 σ=0.05）
- 结论：标定流程可用；合成数据上的偏差在噪声范围内

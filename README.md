# NAND FLASH Endurance Research

NAND 闪存耐久性（endurance）研究：实验计划、建模工具、测量数据与分析结论。

## 研究范围

- **编程/擦除循环寿命**：记录 P/E 循环数增长过程中的失败位分布与坏块增长
- **数据保持（retention）**：高温烘烤 / 断电放置后的误码率漂移
- **读干扰（read disturb）**：连续读取对相邻页的影响
- **错误特性**：BER / RBER 随循环数的变化，以及 ECC 纠错余量的消耗
- **磨损均衡影响**：不同写入模式（顺序 / 随机 / 冷热数据分离）下的寿命差异

## 目录结构

| 路径 | 内容 |
| --- | --- |
| `docs/` | 实验方案、器件参数、方法说明、数据字典 |
| `nand_endurance/` | 模型与仿真代码（零第三方依赖） |
| `configs/` | 实验参数（JSON） |
| `data/raw/` | 原始测量数据（仓库内附 `pe_cycle_sample.csv` 样例） |
| `data/processed/` | 仿真 / 清洗后数据（CSV，自动生成） |
| `scripts/` | 一键跑实验的入口脚本 |
| `tests/` | 单元测试与端到端测试 |
| `results/` | 报告与图表（自动生成） |

## 快速开始

需要 Python 3.9+，无第三方依赖。

```bash
python -m unittest discover -s tests -v   # 跑测试
python -m nand_endurance all              # 仿真 + 磨损均衡 + 报告
python -m nand_endurance fit              # 用实测数据拟合 wear_scale / beta
```

产物：

- `data/processed/endurance_sweep.csv`、`retention_sweep.csv`、`disturb_sweep.csv`
- `data/processed/wear_level.csv`、`summary.json`、`wear_summary.json`、`fit.json`
- `results/report.md` 与 `results/charts/*.svg`

单独运行某个阶段：

```bash
python -m nand_endurance simulate   --config configs/experiment.json
python -m nand_endurance wear-level --config configs/experiment.json
python -m nand_endurance report     --processed data/processed --out results
python -m nand_endurance fit        --measurements data/raw/pe_cycle_sample.csv
```

也可以 `pip install -e .` 后使用 `nand-endurance` 命令。

## 模型

| 机制 | 公式 | 参数 |
| --- | --- | --- |
| P/E 循环 | `RBER = min(RBER₀·(1+(N/N_w)^β), RBER_sat)` | `wear_scale`、`beta` |
| ECC 失效 | `P_fail = P(Binomial(n, RBER) > t)` | `codeword_bits`、`ecc_correctable_bits` |
| 数据保持 | `RBER_ret = RBER₀·s·(t/t_ref)^m·exp(Ea/k·(1/T_ref−1/T))` | `activation_ev`、`exponent` |
| 读干扰 | `RBER_dist = RBER₀·rate·(R/R_ref)` | `rate` |
| 磨损均衡 | 逐次写分配 → 块擦除次数分布，Gini 衡量均衡度 | `blocks`、`writes` |

推导与局限性见 [`docs/methodology.md`](docs/methodology.md)。

## 当前结果

`python -m nand_endurance all` 在默认配置下的输出（详见 [`results/report.md`](results/report.md)）：

- ECC 上限（`P_fail ≤ 1e-3`）出现在约 **3290 P/E**，高于标称 1500 P/E → 循环判定 **通过**
- 标称循环点 RBER **1.85e-3**，预计坏块 **437 / 43680**
- 85 °C / 168 h 保持叠加 **2.29e-3**，5e6 次读叠加 **9.23e-4**；两者与标称循环叠加后超 ECC 上限 → 最坏情况 **预警**
- 磨损均衡：`greedy` 与 `round_robin` 的 max/mean ≈ 1.01，`sequential` 为 64.0（4 个块被写穿）

这组数字由模型参数决定，替换 `configs/experiment.json` 中的标定值即可更新。

## 测试计划（草稿）

| 项目 | 设定 |
| --- | --- |
| 器件 | 见 [`docs/device-spec.md`](docs/device-spec.md) |
| P/E 循环节点 | 0、50、100、300、500、1k、2k、3k、5k |
| 测试温度 | 室温 / 高温（85 °C） |
| 观测指标 | 失败位数、RBER、ECC 不可纠错误数、坏块数 |
| 每节点样本量 | ≥ 3（关键节点 ≥ 5） |

完整方案见 [`docs/test-plan.md`](docs/test-plan.md)。

## 使用方式

```bash
git clone https://github.com/jintao-github/NAND-FLASH-Endurance-Research.git
cd NAND-FLASH-Endurance-Research
```

## 状态

模型、仿真与报告流程可用；`fit` 子命令可把实测 RBER 反解为 `wear_scale` / `beta`，
用它替换默认参数后重跑 `all` 即可。

## 许可

[MIT](LICENSE)。样例测量数据为合成的占位数据，不代表任何真实器件。

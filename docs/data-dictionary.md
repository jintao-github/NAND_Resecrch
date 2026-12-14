# 数据字典

## `data/processed/endurance_sweep.csv`

| 列 | 类型 | 含义 |
| --- | --- | --- |
| cycles | int | P/E 循环次数 |
| rber | float | 原始误码率（含样本噪声） |
| codeword_failure_probability | float | 码字不可纠概率 |
| bad_blocks | int | 预计坏块数 |
| retention_rber | float | 该循环点叠加保持应力后的 RBER |
| disturb_rber | float | 叠加读干扰后的 RBER |

## `data/processed/retention_sweep.csv`

| 列 | 含义 |
| --- | --- |
| hours | 保持时间（小时） |
| temperature_c | 温度（℃） |
| acceleration | Arrhenius 加速因子 |
| rber | 保持后 RBER |

## `data/processed/disturb_sweep.csv`

| 列 | 含义 |
| --- | --- |
| reads | 累计读取次数 |
| rber | 读干扰后 RBER |
| increment | 相对全新状态的增量 |

## `data/processed/wear_level.csv`

| 列 | 含义 |
| --- | --- |
| policy | 磨损均衡策略 |
| block | 物理块号 |
| erase_count | 擦除次数 |

## `data/processed/summary.json`

实验级汇总：器件参数、关键循环点、ECC 上限、坏块预测、各策略 Gini 与最大值。

## `data/processed/fit.json`

`python -m nand_endurance fit` 的输出：拟合得到的 `wear_scale`、`beta`、
对数域 RMSE 与参与拟合的循环点数。

## `data/raw/pe_cycle_sample.csv`

随仓库提供的合成样例数据（由 `scripts/make_sample_data.py` 生成），列定义：

| 列 | 含义 |
| --- | --- |
| die | 裸片编号 |
| block | 块号 |
| cycles | 该样本的 P/E 循环数 |
| bits | 统计的码字比特总数 |
| errors | 观测到的错误比特数 |

# Changelog

## 0.1.0

- 幂律耐久性模型（`wear_scale`、`beta`、饱和值）与坏块增长估计
- 码字失效概率：对数域二项尾部，反解 ECC 上限 RBER
- Arrhenius 数据保持模型与读干扰线性模型
- 四种磨损均衡策略仿真（sequential / round_robin / hot_cold / greedy）与 Gini 统计
- 零依赖 SVG 折线图 / 柱状图，Markdown 报告自动生成
- `fit` 子命令：用实测数据反解 `wear_scale` / `beta`
- 37 个单元测试 + 端到端测试，GitHub Actions 在 3.9 / 3.11 / 3.12 上运行


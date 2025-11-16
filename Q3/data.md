# Q3 数据说明（中国宠物食品产量与出口预测：系统方程 + VAR + 集成）

本任务整合 Q1/Q2 结果，建立两方程系统（产量与出口）并提供 VAR 备选预测，最终输出简单集成结果。

## 输入数据（历史，年频）
- 必要：
  - `production`：中国宠物食品总产量（单位自定但需一致）
  - `exports`：中国宠物食品出口额/量（单位自定但需一致）
  - `china_pet_total`：中国宠物总数量（可由 Q1 的 cats+dogs 历史聚合得到；单位需与历史一致）
  - `global_demand`：全球宠物食品需求（可由 Q2 历史汇总得到；单位需与 Q2 一致）
  - `manufacturing_capacity_index`：制造业产能指数（无量纲或指数）
  - `exchange_rate`：人民币兑美元（或选择一种主要结算汇率，单位需一致）
  - `raw_materials_price`：原材料价格指数

## 未来外生（默认与可选）
- 默认：若未提供未来路径，模型使用“延用最后一年”的基线方法。
- 建议：可将 Q1 预测（cats+dogs）形成未来的 `china_pet_total`，将 Q2 预测形成未来的 `global_demand`，并在 `Q3/input.json` 中显式提供，以提升前瞻可信度。

## 输入文件与格式
- 放置在 `Q3/input.json`（如不存在则使用 `Q3/example_input.json`）。
- 结构参见 `Q3/input_schema.json`（如缺省请参考示例）：`series.<var>` 为 `[{"year": Y, "value": V}]`；`model.forecast_horizon` 为预测年数。

## 模型设定（简述）
- 系统方程（OLS）：
  - 产量 ~ 中国宠物总量 + 产能指数 + 原材价格
  - 出口 ~ 全球需求 + 汇率 + 产量（联动）
- VAR 备选：在 [产量、出口、全球需求、中国宠物总量] 上拟合 VAR（最多2阶，AIC 选阶）。
- 集成：若 VAR 可用，最终为 (系统预测 + VAR预测)/2；否则退化为系统预测。

## 输出数据与文件
- `Q3/outputs/forecast.json`
  - `years`：预测年份
  - `system`：{`production`: [...], `exports`: [...]}（系统方程）
  - `var`：若可用则含 {`production`: [...], `exports`: [...]}，否则为 null
  - `ensemble`：主输出（简单平均或系统）
- `Q3/outputs/diagnostics.json`
  - OLS：两个方程的 `r2` 与 `coefficients`
  - VAR：`order`（选定滞后阶数）
- 图表（英文）：
  - `Q3/figures/production.png`、`Q3/figures/exports.png`

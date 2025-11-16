# Q4 数据说明（政策影响与策略分析：结构断点 + 情景模拟）

本任务在政策变点（结构断点）框架下估计政策/产业变量对目标（出口或产量）的影响弹性，并在基线预测上叠加多情景增量进行模拟比较。

## 输入数据（历史，年频）
- 目标（择一）：
  - `exports` 或 `production`（单位自定且与 Q3 一致）
- 政策与产业变量：
  - `tariff_rate`（关税税率，百分点或 %——请保持一致）
  - `nontariff_index`（非关税壁垒指数）
  - `policy_change_points`（结构断点年份列表，如 [2018, 2020]）
  - `profit_margin`（利润率，百分点或 %）
  - `rnd_ratio`（研发投入占比，百分点或 %）
  - `market_concentration`（市场集中度指数）
  - `env_compliance_cost`（环境合规成本，货币或指数）

## 基线与情景（前瞻）
- 基线 `baseline`：通常来自 Q3 的 `ensemble` 预测，需提供 `years` 与对应的 `exports` 或 `production` 值。
- 情景 `scenarios`：数组，每个元素包含：
  - `name`：情景名称
  - `start_year`：生效年份
  - 变量增量（绝对变化）：
    - `tariff_rate_delta_pp`、`nontariff_index_delta`、`profit_margin_delta_pp`、`rnd_ratio_delta_pp`、`env_compliance_cost_delta`
  - 注：带 `_pp` 的字段按“百分点”理解（对原值做绝对加/减）。

## 输入文件与格式
- 放置在 `Q4/input.json`（如不存在则使用 `Q4/example_input.json`）。
- 结构参见 `Q4/input_schema.json`：
  - `series`：历史数据；`target` 指定目标（默认 `exports`）。
  - `baseline`：基线前瞻路径。
  - `scenarios`：一个或多个政策情景。

## 模型设定（简述）
- 断点回归：在 `policy_change_points` 上加入阶段虚拟项及其与自变量的交互项，估计前后结构变化。
- 情景应用：将增量叠加至未来自变量路径（默认延用历史最后一年水平），用回归模型计算相对基线的影响量并得到情景曲线。

## 输出数据与文件
- `Q4/outputs/scenario_results.json`
  - `target`：目标名称
  - `baseline`：`{years: [...], <target>: [...]}`
  - `scenarios`：数组，含每个情景的 `{name, years, <target>}`
- `Q4/outputs/diagnostics.json`
  - 回归 `r2`、`coefficients`（含断点与交互项）、`break_years`
- 图表（英文）：
  - `Q4/figures/scenario.png`（基线 vs 首个情景对比）

# Q1 数据说明（中国宠物产业发展分析：ARIMAX）

本任务以年度（A）频率建立 ARIMAX（带外生变量）模型，对目标序列（猫、狗或产业规模）进行预测，并输出诊断与图表。

## 输入数据（必须/可选）
- 时间索引：`year`（整数，公历年）；所有序列需按年对齐。
- 目标序列（至少提供其一）：
  - `cats`：中国宠物猫数量（单位自定但需一致，示例：百万只）
  - `dogs`：中国宠物狗数量（单位自定但需一致，示例：百万只）
  - `industry_size`：中国宠物产业规模（货币单位自定，示例：十亿美元）
- 外生自变量（建议尽量多提供，模型会自动筛选）：
  - `gdp_per_capita`（人均GDP）
  - `disposable_income_per_capita`（人均可支配收入）
  - `single_ratio`（单身人口比例，百分比）
  - `age65_plus_rate`（65岁以上比例，百分比）
  - `urbanization_rate`（城镇化率，百分比）
  - `birth_rate`（人口出生率，‰或%——请保持一致）
  - `pet_household_penetration`（养宠家庭渗透率，百分比）
  - `per_pet_annual_spend`（单宠年均消费额，货币单位自定）

## 输入文件与格式
- 放置在 `Q1/input.json`（如不存在则使用 `Q1/example_input.json`）。
- 结构参见 `Q1/input_schema.json`：
  - `metadata.frequency` 固定为 `"A"`；`metadata.country` 建议 `"China"`。
  - `series.<var>` 为数组：`[{"year": 2015, "value": 25.0}, ...]`。
  - `model.target ∈ {"cats","dogs","industry_size"}`；`model.forecast_horizon` 为向前预测年数；`model.max_exogs`（可选）为最多入模外生变量数（默认 5）。

## 处理与假设（关键）
- 缺失值：按行自动剔除（目标/外生必须同年齐备）；外生未来值缺失时默认“延用最后一年”作为基线。
- 外生选择：先按与目标的绝对相关度排序取前 k（默认5），再剔除外生间相关>0.95 的变量，避免多重共线。
- ARIMA 阶数选择：在 (p,d,q) ∈ {0,1,2}^3 中网格搜索，以 AIC 最小为准。
- 置信区间：输出 80% 置信区间用于规划参考。

## 输出数据与文件
- `Q1/outputs/forecast.json`
  - `target`：目标名称
  - `horizon_years`：预测年份数组
  - `forecast`：点预测
  - `lower80`、`upper80`：80%置信区间上下界
- `Q1/outputs/diagnostics.json`
  - `model.order` (p,d,q)、`aic`、`bic`、`selected_exogs`
  - `residual_tests.ljung_box_pvalue_last_lag`、`anderson_darling_stat/pvalue`
- 图表（英文）：
  - `Q1/figures/<target>_forecast.png`（历史+预测+置信区间阴影，seaborn 样式）
  - `Q1/figures/correlation_heatmap.png`（相关性热力图，含目标与各自变量）
  - `Q1/figures/correlation_with_target.png`（与目标的绝对相关柱状图）

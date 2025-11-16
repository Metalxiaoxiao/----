# Q2 数据说明（全球宠物食品需求预测：分国汇总 + 全局ARIMAX校验）

本任务以国家为单位构建需求（宠物数量 × 单宠消费），对各国未来需求进行外推并汇总为全球需求；同时用全局 ARIMAX 进行验证性预测。

## 输入数据（每个国家可提供的序列）
- 时间索引：`year`（整数，年频）。
- 必要/优先：
  - `cats`、`dogs`：宠物猫/狗数量（单位自定且一致，示例：百万只）
  - `per_pet_consumption`：单宠消费额（货币单位自定）
  - 若缺失 `per_pet_consumption` 或 `demand`，可提供 `gdp_per_capita`，模型会通过横截面弹性近似推断（cons ≈ α·GDPpc^β）。
- 可选增强：
  - `demand`（若已给出现有需求，可直接使用）
  - `urbanization_rate`、`price_index`、`fx_rate` 等，用于研究或未来扩展（当前主流程不强依赖）。

## 输入文件与格式
- 放置在 `Q2/input.json`（如不存在则使用 `Q2/example_input.json`）。
- 结构参见 `Q2/input_schema.json`：
  - `countries` 数组：每个元素包含 `country` 和 `series`；`series.<var>` 为 `[{"year": Y, "value": V}, ...]`。
  - `model.forecast_horizon`：前瞻年数；`model.weight_method ∈ {"gdp_per_capita","equal"}` 影响全局 ARIMAX 的加权外生索引构造。

## 处理与假设（关键）
- 单宠消费推断：使用最近年份横截面 OLS（ln(cons) ~ ln(GDPpc)）估计 α、β，用以填补缺失国家的 `per_pet_consumption`。
- 组件外推：
  - `cats/dogs/per_pet_consumption/gdp_per_capita` 等，用近三年 CAGR 外推（不足三年则用可得区间）。
- 全球汇总：以“各国需求预测之和”为主结果；全局 ARIMAX 仅作校验性参考。

## 输出数据与文件
- `Q2/outputs/forecast_global.json`
  - `countries`: 数组，每国包含：
    - `history`: `{year: [...], demand: [...]}`
    - `forecast`: `{year: [...], demand: [...]}`
  - `global`:
    - `history`: 全球历史总需求（汇总）
    - `forecast_sum`: 汇总法的全球预测（主结果）
    - `forecast_arimax`: 全局ARIMAX校验预测（若拟合失败可能为 null）
  - `notes`: 消费弹性估计参数与加权方法说明
- 图表（英文）：
  - `Q2/figures/global_demand.png`（历史 + 汇总预测曲线）

# gdp_per_capita_country 数据收集表 (Data Sheet)

- 变量名: gdp_per_capita_country
- 单位: [美元/人]
- 覆盖期: [YYYY–YYYY]
- 国家/地区: [如 USA / CHN / JPN]
- 来源: [世界银行/官方统计]
- 口径/备注: [名义/实际；购买力平价请注明；汇率口径]

使用方式:
- 为多国收集；可每国一份 JSON，或合并表并注明口径。
- 建模使用(单国) JSON 结构: {"year": <int>, "value": <number>} 数组。

示例(单国):
```json
[
  {"year": 2019, "value": 63000},
  {"year": 2020, "value": 63000}
]
```

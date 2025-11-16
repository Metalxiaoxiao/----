# demand 数据收集表 (Data Sheet)

- 变量名: demand
- 单位: [十亿美元]
- 覆盖期: [YYYY–YYYY]
- 国家/地区: [如 USA / CHN / Global]
- 来源: [行业报告/官方统计]
- 口径/备注: [含/不含特定品类；名义/实际；换算说明]

使用方式:
- 若存在官方/权威口径可直接使用；否则由 (cats+dogs)*per_pet_consumption 构造。
- 建模使用的 JSON 结构(单国): 数组元素 {"year": <int>, "value": <number>}。

示例(单国):
```json
[
  {"year": 2019, "value": 95.0},
  {"year": 2020, "value": 97.5}
]
```

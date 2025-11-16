# per_pet_consumption 数据收集表 (Data Sheet)

- 变量名: per_pet_consumption
- 单位: [美元/只/年]
- 覆盖期: [YYYY–YYYY]
- 国家/地区: [如 USA / CHN / JPN]
- 来源: [行业报告/调查/第三方]
- 口径/备注: [是否含医疗；税前/税后；名义/实际]

使用方式:
- 缺失时可由 GDPpc 推断(横截面弹性)；但优先使用真实观测。
- 建模使用的 JSON 结构(单国): 数组元素 {"year": <int>, "value": <number>}。

示例(单国):
```json
[
  {"year": 2019, "value": 420},
  {"year": 2020, "value": 440}
]
```

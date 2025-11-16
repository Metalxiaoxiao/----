# urbanization_rate_country 数据收集表 (Data Sheet)

- 变量名: urbanization_rate_country
- 单位: [%]
- 覆盖期: [YYYY–YYYY]
- 国家/地区: [如 USA / CHN / JPN]
- 来源: [世界银行/官方统计]
- 口径/备注: [常住人口定义；分子分母口径]

使用方式:
- 研究/可选增强变量；如收集请保持口径一致。
- JSON 结构(单国): 数组元素 {"year": <int>, "value": <number>}。

示例(单国):
```json
[
  {"year": 2019, "value": 82.5},
  {"year": 2020, "value": 83.0}
]
```

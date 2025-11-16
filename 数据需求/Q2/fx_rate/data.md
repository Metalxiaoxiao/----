# fx_rate 数据收集表 (Data Sheet)

- 变量名: fx_rate
- 单位: [本币/USD]
- 覆盖期: [YYYY–YYYY]
- 国家/地区: [如 CNY/USD, EUR/USD]
- 来源: [央行/IMF]
- 口径/备注: [年均/期末；数据来源与处理]

使用方式:
- 主要用于货币统一口径与对比；请记录计算方式。
- JSON 结构(单国): 数组元素 {"year": <int>, "value": <number>}。

示例(单国):
```json
[
  {"year": 2019, "value": 6.90},
  {"year": 2020, "value": 6.90}
]
```

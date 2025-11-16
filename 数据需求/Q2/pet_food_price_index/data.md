# pet_food_price_index 数据收集表 (Data Sheet)

- 变量名: pet_food_price_index
- 单位: [指数]
- 覆盖期: [YYYY–YYYY]
- 国家/地区: [Global 或 指定国家]
- 来源: [行业数据/统计机构]
- 口径/备注: [基期、构成、加权方法]

使用方式:
- 研究/可选增强变量；如收集请记录基期与构成。
- JSON 结构: 数组元素 {"year": <int>, "value": <number>}。

示例:
```json
[
  {"year": 2019, "value": 100},
  {"year": 2020, "value": 105}
]
```

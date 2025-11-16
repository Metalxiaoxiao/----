# country_dogs 数据收集表 (Data Sheet)

- 变量名: country_dogs
- 单位: [百万只]
- 覆盖期: [YYYY–YYYY]
- 国家/地区: [如 USA / CHN / JPN]
- 来源: [行业/统计/报告/链接]
- 口径/备注: [年末/年均；宠物定义；样本与范围]

使用方式:
- 建议每个国家一份 JSON；或在 `source_note.md` 说明多国合并口径。
- 建模使用的 JSON 结构(单国): 数组元素 {"year": <int>, "value": <number>}。

示例(单国):
```json
[
  {"year": 2018, "value": 70},
  {"year": 2019, "value": 72}
]
```

# MDP 核心 0.2.0

[机器契约](../mdp/core-0.2.schema.json) · [综合样例](../examples/composite.json) · [路线图](roadmap.md)

沿用 [0.1 的时间、版本和保留规则](core.md)。新包的 core_version 为 0.2.0。0.1 原文件按原版读取，不强制迁移，未采集的信息保持未知。模块版本独立。0.2 对同类对象使用集合，允许并列的场景、行情与讲解。旧版 mdp.tracks 样例仍属于 0.1 核心。新结构用下表分解其内容。新旧核心不可仅替换版本号。

## 清单与扩展

模块以命名空间 ID 为键，version、required 和 data 必填。schema 为描述性契约定位符，dependencies 映射到精确依赖版本，capabilities 列举能力，metadata 附带生产信息。对象、事件、模块和顶层可带 extensions，键须使用命名空间，内容按 JSON 值保留。读取端使用本地契约，绝不执行包内代码或下载 schema。未知可选模块跳过并保留，未知必需模块与已知模块的缺失依赖阻止完整加载。

checksum 为 sha256: 加 64 位小写十六进制，范围仅为模块 data。当前参考编码为 Python json.dumps(ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False) 的 UTF-8 字节，跨语言须复现相同数值表示。容器另对实际文件字节校验。摘要不证明作者身份。signatures 预留 algorithm、key_id、scope、value，未定义信任链。SDK 不为签名背书，不重新封装含签名的包。

## 模块表

除末两项直接用对象外，data.items 是数组。字段细节和类型以机器契约 $defs 为准。参考校验覆盖结构、重要引用和时间顺序，不证明历史价格或经纪商记录真实。

| 模块（均有 mdp. 前缀） | 每项定义 | 约束 |
| --- | --- | --- |
| instruments | instrument | 合约大小、币种、最小变动、精度、点差点数、时区和已展开的 UTC 交易区间 |
| markets | market | instrument_id 加 source 定位独立轨。K 线按开盘时刻归属分段，ticks 允许同毫秒多报价，数组顺序有效 |
| scenes | scene | 网格按行优先，行列比例各合计 1。格子保存独立视口、价格范围、bar_spacing 像素和 right_offset 根数 |
| drawings | drawing | 时间价格锚点、样式、隐藏状态、参数。scene.drawing_ids 只引用初始图形 |
| indicators | indicator | 绑定行情与周期。遵循 [指标约定](indicators.md)，可扩展 type、pane 和 style |
| notes | note | 纯文本和标签、章节、批注、富文本并存，body 为降级内容，富文本不得直接作为 HTML 执行 |
| anchors | anchor | 多对多的对象、录制轨与过程区间 |
| media | asset | MIME、资源键和交付方式。内嵌资源按键查容器，外部引用默认不解析 |
| recordings | recording | 每位老师绑定初始场景和独立时钟。语音、音效、字幕和视频按 [轨道约定](tracks.md)；指针样本按过程时间和窗口记录市场坐标 |
| checkpoints | checkpoint | 保存图表投影，不存媒体字节，媒体按过程时间重新定位 |
| trades | trade | plan、order、execution、position 分开，按市场时间记录，成交可引用订单、持仓。仅描述历史数据，绝不发送交易指令 |
| relations | relation | from_id、to_id 指向已登记的稳定对象，type 表达方向含义 |
| coverage | coverage | 逐市场缺口和引用型媒体 ID。未闭合的行情引用或媒体引用为 partial。已知声明齐全但有未识别模块为 unknown。完整度只对声明范围有效 |
| range-policy | policy | 每周期独立选择 time_range、bar_count、adaptive 或 full，预设参见 [范围约定](indicators.md) |

## 事件与检查点

录制按 (at_ms,seq) 严格递增。drawing.create 和 drawing.update 的 payload 为完整 drawing，delete 只含 id。view.change 携带 cell_id 和 range_ms，timeframe.change 携带 cell_id 和 tf，note.edit 携带 id 和替换后的 body，market.seek 携带 market_time_ms。未知事件默认必需，显式 required=false 可跳过。所有修改只作用于本次讲解的临时投影。

检查点 state 包含 market_time_ms、按 ID 索引的 cells、drawings、notes。next_event 是尚未应用的首条事件的零基索引，包含检查点时刻全部同毫秒事件后计数。加载时应验证与从零重建结果一致。示例甲 20 秒检查点包含三次操作，35 秒后支撑线删除，回退仍能重建。乙使用独立的单窗讲解。综合样例采用合成价格及交易记录，外部音频为占位引用。

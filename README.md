# Market Data Package · 行情标准包

**MDP** 用一份可交换的数据描述市场、图表上的分析、讲解过程以及它们之间的关系。它可以只包含一段行情，也可以带有多周期 K 线、画线、笔记和操作时间轴。

**Core 0.3.0 · Python SDK 0.5.0 · 文件容器 0.3.0**。保留 0.1 与 0.2 读写兼容。

[协作批注与作者轨道](spec/collaboration.md) · 可选模块 0.1.0，Core 版本不变；会议运行时由应用实现。

[跨播放器分屏契约](spec/core-0.3.md) · [Schema](mdp/core-0.3.schema.json) · [三格样例](examples/three-pane.mdp)

运行 `python -m mdp seek examples/three-pane.mdp lesson 10000`，观察 M5 构图从居中切换到左侧四分之一。

[按录制删选并生成独立副本](spec/editions.md) · [课堂样例](examples/classroom.mdp)

## 快速验证

```sh
python -m pip install .
python -m mdp inspect examples/composite.mdp
python -m mdp seek examples/composite.mdp a 20000
python -m mdp pack examples/composite.json my-copy.mdp
python -m unittest discover -s tests -v
```

- [0.2 核心与 14 个模块](spec/core-0.2.md) · [机器契约](mdp/core-0.2.schema.json)
- [四窗口双讲师样例](examples/composite.json) · [离线容器](examples/composite.mdp)
- [Python API](spec/sdk.md) · [ZIP 格式与限制](spec/container.md) · [路线图](spec/roadmap.md)

综合样例共享三条行情轨，含模拟成交、讲解字幕和检查点。音频为外部引用，检查报告明确显示五个未内嵌资源。所有案例均为合成数据。

## 从一份讲解开始

打开 [原包 A](examples/lesson-a.json)，再对照 [派生包 B](examples/lesson-b.json)。两份样例使用同一段虚构的 XAUUSD 行情。A 携带 M1、M5、H1 共 73 根。B 从另一个同源数据集补入 4 根 M15，保留 A 的画线、讲解、笔记和未知扩展。

| 过程时间 | 市场时间 UTC | 演示内容 |
| --- | --- | --- |
| 00:00 | 12:30 | 从初始图表开始 |
| 00:10 | 12:30 | 创建趋势线 |
| 00:20 | 12:30 | 标记支撑位 |
| 00:30 | 12:30 | 画出 OB 区域 |
| 00:40 | 12:30 | 添加盈亏比计划 |
| 00:50 | 12:35 | 推进一根 M5，标记模拟入场 |

跳到第 25 秒，只应出现趋势线与支撑位。点选最后一段笔记时，应用可以跳到第 40 秒。播放、高亮、交易模拟和训练数据选择都由应用实现。示例只包含操作和文字，没有音频文件。

## 0.1 兼容资料

- [共享行情、独立讲解、配音、音效与字幕（可选模块 0.2.0 草案）](spec/tracks.md)

- [指标、预热、重绘与范围预设](spec/indicators.md)
- [Vegas 与私有 OB 回放示例](examples/indicators.json)

- [核心封装与兼容规则](spec/core.md)
- [行情、讲解和笔记约定](spec/modules.md)
- [可选模块与升级实例](spec/evolution.md)
- [核心 JSON Schema](schemas/core.schema.json)
- [样例参考实现](tools/reference.py)

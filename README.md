# Market Data Package（MDP）· 行情标准包

**把一张复盘图，变成可以逐步查看的分析过程。**

看一张收盘后的截图，很难回答一个问题。老师画出支撑位时，下一根 K 线已经出现了吗？MDP 把行情推进和讲解进度分开记录。读者可以回到落笔的那一刻，查看当时的行情位置、图表布局和已经画出的线。

MDP 是开放的数据格式，仓库提供 Python SDK、命令行工具和合成样例。最小的用法是交换一段行情。做教学时，还可以让几位学员在同一份行情上各自推演，保留不同的判断顺序，再挑出几份作业发给全班。

## 从哪里开始

| 你的目标 | 入口 |
| --- | --- |
| 在图表里录制讲解、回看交易或组织复盘 | 使用 [同频 TongPin][TongPin]，由应用负责交互、播放和存储 |
| 开发导入、导出、分析工具或自己的播放器 | 留在本仓库，直接读取样例。文件处理可以完全在本地完成 |
| 为同频会议提供建房授权和 WebRTC 信令 | 查看 [PeerDock][PeerDock]。读写 MDP 文件无需启动会议服务 |

## 试一次跳转，看看第 10 秒发生了什么

在仓库根目录使用 Python 3.10 或更高版本。安装后，第一条查询检查文件，第二条查询输出指定时刻的图表状态。

```sh
python -m pip install .
python -m mdp inspect examples/three-pane.mdp
python -m mdp seek examples/three-pane.mdp lesson 10000
```

[三格样例](examples/three-pane.mdp) 左侧显示小时图，右上和右下分别显示 5 分钟图和 1 分钟图。`inspect` 应报告 `complete`。在 `seek` 输出中找到 `cells.m5.anchor.x`，值为 `0.25`。把最后一个参数改为 `9999` 再试一次，值为 `0.5`。相隔一毫秒，同一行情点从画面中央移到左侧四分之一处。

这正是播放器能在不同尺寸的屏幕上复现构图的原因。文件保留行情点和相对位置，应用按自己的绘图区换算像素。命令行返回 JSON，方便直接写自动化测试。

## 一份文件如何组织一次复盘

| 层次 | 保存什么 | 这样设计的好处 |
| --- | --- | --- |
| 行情 | 来源、品种、周期和数据段 | 不同讲解能复用同一份行情，同名品种也能区分券商来源 |
| 场景 | 窗口布局、每格引用的行情、视野和初始图形 | 一打开就知道讲师从哪里开始看，放大单格后还能恢复原布局 |
| 录制 | 从初始场景开始，按过程时间排列画线、切换周期、推进行情等事件 | 行情可以暂停，讲解继续。每条独立录制都有自己的进度 |
| [协作扩展](spec/collaboration.md) | 作者与图层、画线、声音片段的对应关系 | 多人共用一个场景时，播放器可单独隐藏某人的批注或静音，无需复制行情 |
| [文件容器](spec/container.md) | ZIP 内的 JSON 清单、索引和可选附件 | 同一包中相同附件只存一份，读取时核对长度和摘要。外部引用仍需另行提供 |

## 选一个接近你用途的样例

- **做播放器**　从 [Core 0.2 的基础模块](spec/core-0.2.md) 读起，再看 [Core 0.3 的分屏与视图规则](spec/core-0.3.md) 和 [JSON Schema](mdp/core-0.3.schema.json)。[协作样例](examples/collaboration.json) 可用于测试按作者筛选。
- **整理作业**　[课堂样例](examples/classroom.mdp) 包含导师、十名学员和一次重交。按[独立副本示例](spec/editions.md)选择整条录制，新文件可脱离原包打开。共享场景里的批注仍会保留，发布前请核对内容与授权。
- **处理不完整的材料**　[双讲师四窗口样例](examples/composite.json) 共享三条行情轨，含模拟成交、字幕和检查点。运行 `python -m mdp inspect examples/composite.mdp` 可看到五个未内嵌资源。用 `python -m mdp pack examples/composite.json my-copy.mdp` 重新打包也不会自动下载音频。

当前版本为 **Core 0.3.0、Python SDK 0.5.0、容器 0.3.0、可选协作模块 0.1.0**。这些版本独立演进。详见 [Python API](spec/sdk.md)、[Core 0.2 Schema](mdp/core-0.2.schema.json) 和[路线图](spec/roadmap.md)。运行 `python -X utf8 -m unittest discover -s tests -v` 可检查本地实现。

## 为什么需要两条时间轴

打开 [原包 A](examples/lesson-a.json)，再对照 [派生包 B](examples/lesson-b.json)。两份样例使用同一段虚构的 XAUUSD 行情。A 含 1 分钟、5 分钟和 1 小时三个周期，共 73 根 K 线。B 从另一个同源数据集补入 4 根 M15，保留 A 的画线、讲解、笔记和未知扩展。

| 过程时间 | 市场时间 UTC | 演示内容 |
| --- | --- | --- |
| 00:00 | 12:30 | 从初始图表开始 |
| 00:10 | 12:30 | 创建趋势线 |
| 00:20 | 12:30 | 标记支撑位 |
| 00:30 | 12:30 | 标出订单块（OB）区域 |
| 00:40 | 12:30 | 添加盈亏比计划 |
| 00:50 | 12:35 | 推进一根 M5，标记模拟入场 |

跳到第 25 秒，只应出现趋势线与支撑位。点选最后一段笔记时，应用可以跳到第 40 秒。播放、高亮、交易模拟和训练数据选择都由应用实现。示例只包含操作和文字，没有音频文件。

## 0.1 兼容资料

SDK 仍支持读写旧包。以下资料用于维护旧文件，新项目请优先阅读上面的 0.2 与 0.3 规范。

- [共享行情、独立讲解、配音、音效与字幕（可选模块 0.2.0 草案）](spec/tracks.md)
- [指标、预热、重绘与范围预设](spec/indicators.md)
- [Vegas 与私有 OB 回放示例](examples/indicators.json)
- [核心封装与兼容规则](spec/core.md)
- [行情、讲解和笔记约定](spec/modules.md)
- [可选模块与升级实例](spec/evolution.md)
- [核心 JSON Schema](schemas/core.schema.json)
- [样例参考实现](tools/reference.py)

[TongPin]: https://github.com/26055423/TongPin
[PeerDock]: https://github.com/26055423/PeerDock

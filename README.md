# Market Data Package（MDP）· 行情标准包

MDP 是同频项目自研并公开的**行情与复盘数据交换规范**。最小的包可以只带一段行情。完整的包还能描述多窗口图表、指标结果、画线、交易记录以及多人的独立讲解。第三方工具可以直接读取文件，在本地还原某一时刻的图表状态，无需安装同频或连接会议服务。

**规范把场景也纳入交换范围。** 同一组 K 线，在小时图上看趋势、在 5 分钟图上标记区域、在 1 分钟图上推演入场，三格图如何排列、各自看到哪一段、讲解者何时切换焦点，都有可读取的数据表示。播放器可以重新绘制这些对象，读者也能在接收端继续缩放和分析。

[架构与数据流](spec/architecture.md) · [Core 0.3 规范](spec/core-0.3.md) · [JSON Schema](mdp/core-0.3.schema.json) · [Python SDK](spec/sdk.md) · [示例文件](examples/) · [同频桌面版与 Docker 发行页][TongPin]

## 像游戏录像一样回放交易

MDP 的回放原理类似《星际争霸》的 Replay 和《Counter-Strike》的 Demo。游戏引擎根据对局记录重现比赛，复盘软件则根据行情、初始场景和带时间戳的事件重绘图表，按顺序还原已记录的交易、画线、视角变化和讲解。

**画面在播放时生成，文件无需逐帧保存屏幕图像。** 例如，讲解者在一张静止的图表上讲了五分钟，图表轨只需保留场景和期间发生的变化。仓库中的[三窗格回放样例](examples/three-pane.mdp)仅约 **32 KiB**。这是一个不含音视频的示例，实际体积取决于行情数据量、事件数量和随包保存的语音、附件等内容。

这种紧凑性也意味着回放依赖播放器的协议支持。能读出 K 线的工具未必能还原多窗格布局、指标图形或同步讲解。交换文件时，应确认接收端支持该包使用的 Core 版本和所需模块。

## 设计取舍

| 设计 | 文件保存什么 | 对接收端的意义 |
| --- | --- | --- |
| 两条时间轴 | 市场时间用 UTC 毫秒。每条录制有独立的过程时钟，事件按 `(at_ms, seq)` 排序 | 暂停行情讲解 40 秒，再推进一根 K 线。跳转到某一秒时可以区分当时已有的标注和后来补画的线 |
| 多源行情与独立录制 | 行情轨以品种引用和来源区分。多条录制可以引用同一段行情，各自拥有初始场景与事件序列 | 两家券商的同名品种保持独立。导师和学员可以复用一份行情，各自保留判断顺序 |
| 跨屏构图 | 窗格有稳定 ID，布局用相对矩形。视图锚点同时记录市场时间、价格和绘图区相对位置 | 屏幕尺寸变化时，播放器仍能把同一根 K 线放在预期位置。缺少锚点时可以退回到时间和价格范围 |
| 指标交付 | [指标约定](spec/indicators.md)区分算法定义、初始化状态和输出结果 | 可以只分享私有指标画出的区域。接收端能展示已保存的结果，能否续算取决于算法、初始状态和输入数据 |
| 协作归属 | [可选协作模块](spec/collaboration.md)把作者关联到图层、图形和语音片段 | 兼容的播放器可以单独隐藏某人的批注或静音。多个作者可在同一条录制内协作，也可分别提交独立录制 |

## 用命令行验证一次视图变化

在仓库根目录使用 Python 3.10 或更高版本。

```sh
python -m pip install .
python -m mdp inspect examples/three-pane.mdp
python -m mdp seek examples/three-pane.mdp lesson 9999
python -m mdp seek examples/three-pane.mdp lesson 10000
```

[三格样例](examples/three-pane.mdp) 左侧是 H1，右上是 M5，右下是 M1。`inspect` 返回 `complete`。后两条命令按过程毫秒读取同一条录制，比较输出中的 `cells.m5.anchor`。

| 过程时间 | `time_ms` | `price` | `x` | `y` |
| --- | ---: | ---: | ---: | ---: |
| 9,999 ms | 1797592200000 | 2650.50 | 0.50 | 0.50 |
| 10,000 ms | 1797592200000 | 2650.50 | 0.25 | 0.50 |

锚点的时间和价格都没变，屏幕位置从中央移到了左侧四分之一处。SDK 算出目标状态，图表引擎负责换算像素。不同引擎可以有不同的字体、坐标轴和工具栏，规范不要求画面逐像素一致。

## 从同一份行情导出不同作品

[课堂样例](examples/classroom.mdp) 包含导师、十名学员和一次重交。下面的代码保留导师和三份作业，第二位学员使用重交稿。生成的文件带有这些录制依赖的场景、行情和附件，可以脱离原包打开。

```python
import mdp

package, blobs = mdp.load("examples/classroom.mdp")
selected, media = mdp.edition(package, blobs, keep=["teacher", "s01", "s02-v2", "s03"])
mdp.save("selected.mdp", selected, media)
```

**筛选录制不会自动脱敏。** 共享场景中的初始批注和引用行情轨的全部数据段仍会保留。出题时若只允许学员看到某一时刻以前的行情，需要由应用限制交付的数据范围。导出前还应核对姓名、语音和笔记的分享授权。详见[独立副本规则](spec/editions.md)。

## 文件结构与兼容性

[`.mdp` 容器](spec/container.md)使用 ZIP 封装。`manifest.json` 保存数据模块，`index.json` 记录清单与附件索引，`blobs/` 按 SHA-256 存放二进制内容。同一包内相同字节只保存一次。独立副本各自携带所需资源，因此多次导出会占用额外空间。

- **完整性有边界。** 长度和摘要用于检查文件与索引是否一致，不能证明作者身份、成交真实性或录制授权。SDK 不执行包内代码，也不自动下载外部资源。
- **不完整的材料可识别。** [双讲师样例](examples/composite.json)包含四窗场景、模拟成交、字幕和检查点。`inspect` 会返回 `partial` 并列出未内嵌的资源。重新打包不会自动补入这些文件。
- **扩展独立演进。** 普通读写保留未知可选模块。遇到不支持的必需模块，读取器不能声称完整加载。筛选导出时，SDK 会拒绝无法安全裁剪的依赖。

```sh
python -m mdp inspect examples/composite.mdp
python -m mdp pack examples/composite.json my-copy.mdp
python -X utf8 -m unittest discover -s tests -v
```

## 与同频和 PeerDock 的分工

| 项目 | 负责的部分 |
| --- | --- |
| 本仓库 · MDP | 文件规范、Python SDK、命令行工具和合成样例。可以离线校验、读取、定位和导出 |
| [同频 TongPin][TongPin] | 录制、播放、图表交互、训练隔离和存储。文件里的历史交易只供复盘，读取 MDP 不会发送交易指令 |
| [PeerDock][PeerDock] | 会议协调协议与参考实现。部署的服务实例称为信标服。固定会议室扩展用 PRP 会议室账本迁移成员关系。MDP 不携带入会权限，原会议室解散后，已导出的完整包仍可在另一场会议使用 |

## 规范索引

当前版本为 **Core 0.3.0、容器 0.3.0、Python SDK 0.5.0、协作模块 0.1.0**。新建多窗格包时显式指定 `core_version="0.3.0"`。

- [Core 0.2 基础模块](spec/core-0.2.md) · [0.2 Schema](mdp/core-0.2.schema.json) · [Core 0.3 多窗格、视图与检查点](spec/core-0.3.md) · [协作样例](examples/collaboration.json)
- [Python API](spec/sdk.md) · [路线图与验收边界](spec/roadmap.md)

### 旧版兼容资料

SDK 仍支持读写 0.1 文件。[原包 A](examples/lesson-a.json)与[派生包 B](examples/lesson-b.json)演示在保留画线、讲解、笔记和未知扩展的同时补入同源 M15 数据。A 中市场时间从 12:30 暂停到讲解第 40 秒，随后在第 50 秒推进到 12:35。讲解第 25 秒只应出现趋势线和支撑位。

- [核心封装](spec/core.md) · [行情、讲解和笔记](spec/modules.md) · [旧版 Schema](schemas/core.schema.json)
- [媒体轨道草案](spec/tracks.md) · [Vegas 与私有 OB 指标示例](examples/indicators.json)
- [可选模块与升级实例](spec/evolution.md) · [样例参考实现](tools/reference.py)

[TongPin]: https://github.com/26055423/TongPin
[PeerDock]: https://github.com/26055423/PeerDock

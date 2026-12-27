# MDP Core 0.3.0 · 跨播放器多窗口构图

[Schema](../mdp/core-0.3.schema.json) · [三格 JSON](../examples/three-pane.json) · [三格 MDP](../examples/three-pane.mdp) · [测试](../tests/test_core03.py)

## 版本选择

本配置使用 core_version 0.3.0，内置模块 version 和它们的精确依赖一并使用 0.3.0。继承 [0.2 数据契约](core-0.2.md)，下述条款替代网格布局、视图变化和检查点约定。SDK 0.4.0 的 create 为兼容旧调用保留 0.2 默认值，新建应显式传 core_version="0.3.0"。ZIP 容器仍为 0.3.0。0.1 与 0.2 原件按原版读取和写回，不能只替换版本号。

## 场景与稳定 ID

一个 scene 内 cells 的数组顺序无语义。用全包唯一 cell.id 关联布局、焦点、视图和图形，不能用窗口序号、周期或临时组件 ID 替代。切换周期、重排或最大化均保留 ID。场景 active_cell 指向初始焦点。录制期间格子集合固定，增减窗口用新场景。

layout.rects 是完整的 {cell_id: [left,top,width,height]} 映射。以排除外层工具栏的工作区为单位矩形，左上角为原点，向右、向下为正。所有格子必须恰好覆盖工作区，宽高为正，不重叠、不越界、无洞，浮点容差 1e-9。允许任意矩形拼接，包括左右非等分和 T 形。分隔线由播放器覆盖边界绘制，共用边界统一取整。窗口内部另有净绘图区，扣除坐标轴、标题和工具条；锚点只相对该格主图净绘图区。

每个 cell 独立声明 market_id、tf 及以下完整视图。除窗口布局之外不共享缩放、滚动或纵轴状态。

| 字段 | 含义 |
| --- | --- |
| anchor | time_ms 为 UTC 开盘毫秒，price 为市场价，x、y 在 [0,1]，左上为 (0,0) |
| visible_bars | 正整数，净绘图区总宽按多少个等宽 K 线间距划分，含留白 |
| right_offset | 非负，可含小数，单位为 K 线间距，小于 visible_bars。建议在绘图区最右侧保留的空白 |
| price_scale | linear 或 log，纵轴向上为高价。对数轴要求正值 |
| price_range | 严格递增的 [低,高]，给出变换后的纵向跨度和降级边界 |
| range_ms | UTC 毫秒 [起,止)，降级时间窗口，允许覆盖右侧未来空白 |

## 定位优先级与降级

1. 先匹配来源、品种和周期。在该格实际可用且严格升序去重的开盘时间中找锚点序号 i0。不能按另一券商补位，不能把休市空档算成 K 线。
2. 锚点位置优先。净绘图区宽 W 高 H，市场点 (i,p) 的相对坐标为 x = anchor.x + (i − i0) / visible_bars，y = anchor.y − (f(p) − f(anchor.price)) / (f(high) − f(low))，f 为恒等或自然对数。像素点为 (W x, H y)。得到的坐标不钳制，越界由播放器裁切。横轴缩放按根数，纵轴缩放按变换跨度。旧 bar_spacing 像素提示不参与计算。
3. right_offset 的留白从 x = 1 − right_offset / visible_bars 开始。与锚点或缩放冲突时先保锚点和跨度，缩减或忽略留白，切勿再次平移整幅图。画线仍使用原始市场坐标，不随降级改写。手动纵轴优先于播放器自动适配。
4. 找不到锚点、无法按根数绘图或没有完整的区间序列时，水平降级到 range_ms；纵轴无法按锚定位时用 price_range，不支持对数时明确降级为线性。无法分屏时可只显示最大化格或当前聚焦格，保留其余格的数据并提示降级。不得伪造缺失 K 线或承诺像素级一致。SDK map_point 在指定开盘时间不存在或对数价非正时返回 None，布局回退由消费者决定。

## 讲解与投影

时间为过程毫秒，(at_ms,seq) 严格递增，同毫秒按 seq 排序。事件在该毫秒生效，保持到下一帧，无隐式插值。连续平移可发送多帧。各事件 payload 如下。

| type | payload 与生效规则 |
| --- | --- |
| view.keyframe | cell_id 和上述六项完整视图，原子替换，其他格不变。0.2 的 view.change 在本版拒绝 |
| timeframe.change | 同 keyframe 再加 tf，目标市场须有该周期，切换时清除旧周期的指标绑定 |
| cell.focus | cell_id，变更焦点。最大化期间不能聚焦隐藏格 |
| layout.change | rects 全量映射，最大化中更新底层布局，恢复后生效 |
| cell.maximize | cell_id，同时聚焦。只显示该格占满工作区，原布局及所有隐藏格状态仍保留 |
| cell.restore | 空对象。退出最大化，保留当前焦点和最近一次底层布局。未最大化时拒绝 |
| drawing.create、drawing.update | 完整 drawing，含 id、cell_id、kind、points。更新不可跨格迁移 |
| drawing.delete | id，可附所属 cell_id，不允许错格删除 |

0.2 的 market.seek、note.edit 仍有效。未知事件按 required 判断，默认必需。回放事件只投影至数据。检查点 state 在原字段之外必须包含 layout、active_cell、maximized_cell（无最大化时为 null），cells 以 ID 索引；校验器对照从头演算。处理同毫秒全部事件之后再存检查点。

## 接入示例

```python
import mdp
package, _ = mdp.load("examples/three-pane.mdp")
state = mdp.project(package, "lesson", 10000)
cell = state["cells"]["m5"]
assert cell["anchor"]["x"] == 0.25
assert mdp.project(package, "lesson", 9999)["cells"]["m5"]["anchor"]["x"] == 0.5
```

样例 0 秒左 H1、右上 M5、右下 M1。2/4/6 秒分别画线，8 秒聚焦 M5，10 秒同一市场点从 50% 到 25%，间距数从 24 到 16。12 秒左右比例从 60:40 到 50:50，14 秒最大化 M5，18 秒恢复最新布局。CLI 使用 python -m mdp seek examples/three-pane.mdp lesson 10000。投影不包含播放器、UI、图表引擎或交易操作。

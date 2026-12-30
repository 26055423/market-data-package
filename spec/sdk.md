# Python SDK 0.5.0

新增 [edition 录制选择与导出](editions.md)。

新增 [Core 0.3 多窗口契约](core-0.3.md)。新建用 create(modules, core_version="0.3.0")，原调用仍默认 0.2。project 支持两版，add_segment 限同核心版本。map_point(cell, opens, time_ms, price) 返回净绘图区相对坐标或 None，opens 必须是该格同源同周期、完整升序且唯一的开盘毫秒序列。

Python 3.10+，在仓库根目录运行 `python -m pip install .`。SDK 使用 jsonschema 验证两个版本的封装。容器的 ZIP 和摘要处理使用标准库。所有操作只处理显式传入的数据。

```python
import mdp

package, resources = mdp.load("examples/composite.mdp")
print(mdp.inspect(package))
frame = mdp.project(package, "a", 20000)
assert "support-a" in frame["drawings"]
assert "support-a" not in mdp.project(package, "a", 35000)["drawings"]
assert mdp.loads(mdp.dumps(package, resources)) == (package, resources)
```

| 入口 | 边界 |
| --- | --- |
| create(modules) | 从模块清单创建独立 0.2 包，自动分配版本 ID 和 UTC 创建时间 |
| load(path)、loads(bytes) | 自动识别明文 JSON 或 .mdp，返回数据字典与资源字典，不提取外部路径 |
| inspect(package)、validate(package) | 检查结构和引用，列出不支持的可选模块与缺口。旧版只校验原版封装和必需模块，保持其内部结构 |
| project(package, recording_id, ms) | 从 0.2 检查点或初始状态恢复图表数据，未渲染或解码媒体 |
| add_segment(package, market_id, donor, donor_id, segment_index) | 取另一个 0.2 包指定行情轨的完整内联段，来源及合约必须一致。支持非重叠添加和精确替换整段缺失。完全重复不创建版本。内部冲突或部分重叠拒绝，调用者先显式分段 |
| save(path, package, resources)、dumps(package, resources) | 输出 ZIP 文件或字节，校验内嵌资源，已有文件不覆盖。资源键使用安全 ASCII ID。新版本的签名生成未实现 |

补齐返回新字典，调用方保留原资源字典。SDK 不主动连接行情库，不代表券商确认数据真实性。0.1 文件可原样读写和封装，不自动生成缺失的 0.2 字段。旧版特定回放见 [旧样例工具](../tools/reference.py)。基础 SDK 不承担第三方模块的语义校验。签名验证、Parquet、复杂重叠合并、通用迁移、实际媒体播放与交易软件接入见 [后续路线图](roadmap.md)。

## 协作归属投影

SDK 0.5.0 增加 mdp.project_collaboration(package, recording_id, at_ms, hidden_layers=(), muted_authors=())。返回共享场景、可见画线的作者/图层、作者目录及默认 voice 轨在该时刻的有效片段和偏移；不执行网络或音频解码。基础 project 不变。参见[协作模块](collaboration.md)。

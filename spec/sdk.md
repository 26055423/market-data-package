# Python SDK 0.5.0

使用 Python 3.10 或更高版本，在仓库根目录运行 `python -m pip install .`。SDK 通过 jsonschema 校验封装，用 Python 标准库读写 ZIP 和校验摘要。所有操作都在本地完成。

下面的例子读取一份双讲师复盘，比较同一条录制在第 20 秒和第 35 秒的画线。最后一行检查打包再读回后，数据与附件是否保持一致。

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
| create(modules, core_version="0.3.0") | 显式创建 0.3 包，省略版本时默认创建 0.2 包，自动分配版本 ID 和 UTC 创建时间 |
| load(path)、loads(bytes) | 自动识别明文 JSON 或 .mdp，返回数据字典与资源字典，不提取外部路径 |
| inspect(package)、validate(package) | 检查结构和引用，列出不支持的可选模块与缺口。旧版只校验原版封装和必需模块，保持其内部结构 |
| project(package, recording_id, ms) | 从 0.2 或 0.3 的检查点或初始状态恢复图表数据，未渲染或解码媒体 |
| add_segment(package, market_id, donor, donor_id, segment_index) | 从同一核心版本（0.2 或 0.3）的另一包中取出指定行情轨的完整内联段，来源及合约必须一致。支持非重叠添加和精确替换整段缺失。完全重复不创建版本。内部冲突或部分重叠拒绝，调用者先显式分段 |
| map_point(cell, opens, time_ms, price) | 返回绘图区相对坐标或 None。opens 必须是该格同源同周期、完整升序且唯一的开盘毫秒序列。详见[分屏规则](core-0.3.md) |
| edition(package, resources, keep=…) | 从未签名的 0.3 包按录制生成[独立副本](editions.md)，keep 和 remove 二选一 |
| save(path, package, resources)、dumps(package, resources) | 输出 ZIP 文件或字节，校验内嵌资源，已有文件不覆盖。资源键使用安全 ASCII ID。新版本的签名生成未实现 |

补齐返回新字典，调用方保留原资源字典。SDK 不主动连接行情库，不代表券商确认数据真实性。0.1 文件可原样读写和封装，不自动生成缺失的 0.2 字段。旧版特定回放见 [旧样例工具](../tools/reference.py)。基础 SDK 不承担第三方模块的语义校验。签名验证、Parquet、复杂重叠合并、通用迁移、实际媒体播放与交易软件接入见 [后续路线图](roadmap.md)。

## 协作归属投影

SDK 0.5.0 增加 mdp.project_collaboration(package, recording_id, at_ms, hidden_layers=(), muted_authors=())。返回共享场景、可见画线的作者/图层、作者目录及默认 voice 轨在该时刻的有效片段和偏移；不执行网络或音频解码。基础 project 不变。参见[协作模块](collaboration.md)。

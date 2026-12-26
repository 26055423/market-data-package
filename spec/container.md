# .mdp 文件容器 · 0.3.0

容器保存一份完整的 UTF-8 JSON 数据包和可选的二进制资源。容器版本独立于核心与模块版本。把 0.1.0 的 JSON 装进 0.3.0 容器不需要修改原有 revision_id 或增加虚构的模块。

## 文件结构

| ZIP 成员 | 内容 |
| --- | --- |
| index.json | 版本、清单摘要及资源键索引 |
| manifest.json | 原包 JSON 对象，含未知扩展 |
| blobs/后接 64 位小写十六进制摘要 | 音频、图片、列式数据等原始字节。相同字节只写一次 |

索引只允许三个键。container_version 固定为字符串 0.3.0，manifest 是清单描述符，resources 是从资源 ID 到描述符的对象，无资源时为空对象。ID 匹配 `[A-Za-z0-9][A-Za-z0-9_.-]{0,127}`，不能直接用作文件路径。描述符仅含 sha256 和 size，分别为未压缩字节的 SHA-256 小写十六进制摘要和字节长度整数。清单按实际文件字节校验，不重排 JSON 再算摘要。摘要只能检查内容与索引是否一致，不能证明作者身份，数字签名另行规定。

## 兼容性与限制

- 仅接受单卷 ZIP，不使用 ZIP64、归档注释、加密、目录成员或链接。读取支持 STORE 和 DEFLATE。参考写入器固定成员顺序和时间，使用 STORE，资源数据天然去重。
- 参考内存实现限制文件和展开后的唯一成员总量各 128 MiB，资源键 2048 个，清单 16 MiB，索引和中央目录各 1 MiB。超限应分包或采用外部引用。
- JSON 全程 UTF-8，拒绝重复键、非有限数值和不可移植整数。原文件的空白及键顺序不保证保留。只读内存，不按成员路径解压，不追踪网络引用，不执行任何载荷。
- 成员缺失、重复、额外文件、摘要或长度不符时整包拒绝。业务层继续验证模块、引用权限和可用性，外部媒体不能自动变成包内资源。

## 标准库参考接口

```python
from mdp.container import dumps, loads

blob = dumps(package, {"voice-1": audio_bytes})
restored, resources = loads(blob)
assert restored == package and resources["voice-1"] == audio_bytes
```

这里的 package 为可序列化的数据包字典。资源必须为 bytes。容器层无业务依赖，格式错误抛出 ValueError。可执行测试见 [test_container.py](../tests/test_container.py)。

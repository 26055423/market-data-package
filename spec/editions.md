# 独立录制副本与发布版 · SDK 0.4.1

[课堂文件](../examples/classroom.mdp) 包含导师、十名学员及 s02 的重交版本。音效为合成提示音，作业为合成数据。[JSON](../examples/classroom.json) 仅供检查清单，实际附件在 .mdp 文件中。

选择单位是整条 recording，含初始场景、操作、各语言配音、字幕、音效和关联数据。每次输出都是无需原包即可打开的新文件。parents 只记录来源版本 ID，无需回查。没有文件系统链接，没有下载地址。相同内容在同一包内可去重，跨包独立。源文件仍占空间，另存后不会自动删除。

```python
import mdp
p, blobs = mdp.load("examples/classroom.mdp")
edited, media = mdp.edition(p, blobs, remove=["s02"])
mdp.save("corrected.mdp", edited, media)
selected, media = mdp.edition(edited, media, keep=["teacher", "s01", "s02-v2", "s03"])
mdp.save("selected.mdp", selected, media)
```

Core 0.3 录制可选 note_ids、trade_ids 和 asset_ids，空数组明确表示无关联。存在笔记或交易时，选中的每条录制必须明确这些归属。音视频片段还自动带入对应资产。主图、行情和指标按引用随包复制。场景内共用的初始图形和所引用市场的全部数据段视为共享内容；私有画线放入录制事件或独立场景。缺失资源、未知模块、签名、未解析的外部引用或断开的硬依赖会阻止导出。选中对象的扩展内容原样保留。

独立作业宜在首次提交时写入自己的全部操作。旧稿和重交稿可通过 supersedes 关系关联，移除旧稿时关系自动脱落。若在批改中直接依赖其他轨道的内容，应先将所需内容复制到本轨。编辑器不自动重建被删作品。

输出按白名单重建，保留两端均存在的直接关系和对应时间锚点，不带旧检查点、范围预设、汇总缓存、包和模块的自定义元数据。对输出重新计算完整性。此接口不检查授权、姓名、正文、附件内容、共享场景或扩展内可能出现的个人信息，发布前需另行审阅。会员规则由应用转为 keep 名单，不属于协议。

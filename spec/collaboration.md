# 协作批注与作者轨道 · mdp.collaboration 0.1.0

这是叠加在 Core 0.3 上的可选模块，不改变 Core 0.3 或 ZIP 容器的版本。

[Schema](../mdp/collaboration-0.1.schema.json) · [合成样例](../examples/collaboration.json) · [SDK](../mdp/collaboration.py) · [回归用例](../tests/test_collaboration.py)

## 数据来源独立，批注共同叠加

行情来源由 mdp.markets 标识；场景的每个 cell 指向确定的 market。主持人和 A 的行情不能因品种相同而合并。所有作者都可以在当前共享 scene 上批注，图层按作者分开管理，默认同时叠加显示。

A 在主持人的场景画线，该对象的作者是 A、scene 仍是主持人的场景。切换为 A 的数据需要新的场景或独立子 MDP，不能把旧批注移过去。应用不得以数组序号、显示姓名或像素位置替代对象 ID、场景 ID 和市场时间/价格坐标。

本模块只补充归属索引，不重复存储行情、图形几何、图表事件或音频字节。实时编辑权限由应用验证；文件中的姓名和 author_id 不构成身份认证、著作权证明或录制授权。

## 模块与字段

模块名 mdp.collaboration，独立版本 0.1.0，required 必须为 false。精确依赖 mdp.scenes 0.3.0 和 mdp.recordings 0.3.0。附加依赖如声明，也必须是包中存在且版本匹配的 Core 0.3 模块。

| data 字段 | 内容 |
| --- | --- |
| authors | 包内作者目录，每项 id、name；姓名可重复，id 不可重复 |
| layers | id、author_id、scene_id；一个作者可在多个场景拥有不同图层 |
| drawing_bindings | drawing_id、layer_id；每个图形至多绑定一个图层 |
| voice_bindings | recording_id、track_id、asset_id、author_id；指定 voice 轨中一个音频资源的讲述者 |

作者和图层使用模块局部 ID 空间；drawing、scene、recording、track 和 asset 引用原 Core ID。对一个图形的归属绑定终身不变，包括删除之后；同一 ID 重建也不改变作者。绑定必须指向初始图形或录制中创建的图形，图形所在场景必须唯一且与 layer.scene_id 一致。不能给不存在的图形、其他场景的图形或不存在的 voice 片段声明作者。

未绑定的画线或声音可以存在，读取器应展示为未标注作者，不应猜测其归属，也不能宣称作者目录一定完整。时间仍使用录制的局部过程毫秒，市场坐标使用 UTC 毫秒。会议的全局时间、参会区间、来源段清单由应用层管理。

## 声音轨与回放

为了兼容只选择一条默认 voice 轨的播放器，多人声音可以放在同一条 voice 轨的重叠 clips 中，分别绑定每个 asset 的作者。一个资源在同一 recording/track 中只有一个作者；同一人也可以有多个资源。SDK 投影返回当前有效 clips 和偏移，音频解码与混音交给播放器。

默认合成全部图层和默认声音轨。隐藏图层、按作者静音只是本地播放选择，不修改底层行情、事件、原文件或其他人的显示。房间成员权限、谁能改变视角、房管换届、投票与副本授权不写入本模块。

## 兼容与派生

不认识本模块的播放器可继续按原 Core 事件展示合成画面和默认声音，提示作者控制不可用，并在无关的完整读写中保留未知模块。认识 0.1.0 的读取器必须验证引用；格式错误不能静默猜测修复。未来未知可选版本保留并报告不支持；未知必需版本仍拒绝。

SDK 的 recording 筛选会保留被选场景和录制可达的作者索引、图层、画线与声音绑定，丢弃其他录制的声音绑定。共享初始场景的批注仍是共享内容；筛选一条录制并不自动删除同场景其他人的所有批注。未知扩展或无法确定依赖时仍拒绝不安全裁剪。

    import mdp
    p, blobs = mdp.load("examples/collaboration.json")
    combined = mdp.project_collaboration(p, "lesson", 6000)
    without_a = mdp.project_collaboration(p, "lesson", 6000,
                                          hidden_layers=["layer-a"])

基础 project 的输出保持不变。project_collaboration 添加作者、图层和当前默认轨有效声音信息，应用可以据此做筛选界面。

## 仓库边界

本仓库维护格式、Schema、校验器、投影器、样例及兼容用例。同频负责会议连接、邀请与准入、唯一操作权、各自图层编辑、节目单、参会副本、网络转发与管理员选举。应用保存独立 MDP 时应包含完整初始场景，不能要求读取器访问上一段或在线会议。

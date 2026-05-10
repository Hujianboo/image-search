## Context

当前实现使用 Milvus Lite，把图片文件名和标签编码成 n-gram 向量，再写入 `.data/milvus_images.db`。这对演示向量数据库流程很有用，但对于真正想用的本地 CLI 工具来说偏重：用户的核心需求是进入一个图片目录，对当前目录这一层图片建立索引，然后通过终端和一个轻量页面查看、搜索这些图片。

新的产品形态应该是“目录即项目”：用户在哪个目录运行命令，默认就索引哪个目录的单层图片，索引数据库也保存在当前目录下。这样不需要全局服务，也不需要用户理解 Milvus collection。

## Goals / Non-Goals

**Goals:**

- 将 `image-search` 做成当前目录级的图片向量化 CLI 工具。
- 默认只扫描当前工作目录下的单层图片，不递归进入子目录。
- 默认将索引文件保存在当前工作目录，例如 `.image-search.db`。
- 使用可插拔 embedding 模型层，默认使用 OFA-Sys Chinese-CLIP，并支持 open_clip/SigLIP 等不同图片语义模型，而不是把字符 n-gram 或某个具体模型写死。
- 将向量存储抽象出来，默认使用 SQLite 本地文件型存储。
- Web 控制台只浏览当前目录图片、索引状态、配置和搜索结果。
- 保持 CLI-first，页面只是本地目录的调试和浏览入口。

**Non-Goals:**

- 不做任意深度目录递归索引。
- 不做全局图片库或跨目录统一索引。
- 不强制使用 Milvus Lite 或服务型向量数据库。
- 不构建 React、Vue 或其他 SPA 前端应用。
- 不加入文档/PDF/代码等非图片文件索引。
- 不做多用户、远程访问或权限系统。

## Decisions

1. 默认 scope 是当前工作目录的单层图片。

   `image-search index` 默认扫描 `Path.cwd()` 下的图片文件，只处理直接子文件，不进入子目录。这样工具心智简单：进入哪个图片目录，就操作哪个图片目录。

   备选方案：支持任意目录和递归扫描。拒绝原因：范围会快速扩大，涉及重复文件、目录排除、跨目录存储和权限边界，超出当前想要的轻量工具形态。

2. 数据库跟随当前目录。

   默认索引文件放在当前工作目录下，例如 `.image-search.db`。这让索引和图片天然绑定，移动目录时也容易理解。后续可以允许 `--db` 覆盖，但默认不使用全局 `.data/`。

   备选方案：继续使用项目根目录 `.data/milvus_images.db`。拒绝原因：这会让索引和图片目录解耦，用户在多个目录间切换时容易混乱。

3. 去掉对 Milvus Lite 的默认绑定，改为 SQLite 本地向量存储。

   Milvus Lite 的 collection 概念和文件锁行为对这个场景偏重。本次默认实现确定为 SQLite，数据库文件为当前目录下的 `.image-search.db`。代码层面仍提供 `VectorStore` 抽象，避免后续被具体存储锁死，但产品和文档不再把 LanceDB 作为本次候选。

   SQLite store 初始实现建议使用 Python 标准库 `sqlite3` 管理 schema 和 metadata，并把向量以 float32 BLOB 或等价稳定格式保存。搜索时先按当前目录规模做有界读取和本地 cosine/dot product 计算；后续如果需要更大规模，再在同一 `SQLiteVectorStore` 内部接入 `sqlite-vec` 这类扩展作为可选加速，而不是改变外部 store API。

   备选方案：继续使用 Milvus Lite。保留为未来可选 backend 可以，但不作为默认实现。

   备选方案：使用 LanceDB。拒绝原因：当前工具目标是目录级、单文件、易理解的 CLI；SQLite 文件和用户心智更贴合，也减少额外存储运行时依赖。

4. 图片 embedding 使用可插拔模型层。

   当前 n-gram embedder 只能表达文件名和标签，不能真正理解图片内容。新实现应引入 `EmbeddingProvider` 抽象，而不是在索引流程中直接调用某个具体模型。默认 provider 确定为 `chinese_clip`，默认模型为 `OFA-Sys/chinese-clip-vit-base-patch16`，优先服务中文文本搜索本地图片的场景。代码结构仍必须允许后续接入 open_clip、SigLIP、其他 CLIP checkpoint、远程 embedding API 或零模型 metadata fallback。文件名和标签仍然作为 metadata 保存，也可以作为后续混合检索信号。

   provider 接口需要覆盖：

   - `provider_id`: 稳定 provider 标识，例如 `chinese_clip`、`open_clip`、`siglip`、`metadata`。
   - `model_id`: 具体模型或 checkpoint 标识，例如 `OFA-Sys/chinese-clip-vit-base-patch16`。
   - `modality`: 支持的输入能力，例如 image、text，搜索文本查询时必须能产出同一向量空间的 query embedding。
   - `dimension`: 向量维度，索引写入前必须可确定。
   - `embed_images(paths)`: 批量图片向量化。
   - `embed_texts(texts)`: 批量文本 query 向量化。
   - `describe()`: 返回 provider、model、维度、设备、缓存或依赖状态，供 `doctor`、`config show` 和控制台展示。

   provider 应通过注册表创建：配置只存 `embedding.provider`、`embedding.model`、可选 `embedding.device`、`embedding.batch_size` 和 provider 私有参数。索引流程只依赖抽象接口，不直接 import `chinese_clip`、`open_clip`、`transformers` 或具体模型包。

   备选方案：继续使用 n-gram。拒绝原因：它无法支撑“查看当前目录图片并做图片语义搜索”的核心体验。

   备选方案：默认使用 open_clip ViT-B/32。拒绝原因：当前主要查询语言更偏中文，Chinese-CLIP 更贴近“中文词搜索本地图片”的默认体验。

   备选方案：把 Chinese-CLIP 写成唯一实现。拒绝原因：这样后续切换 open_clip、SigLIP、远程模型或更轻 fallback 时会牵动 CLI、索引、搜索和 Web 多处逻辑。

5. CLI-first，控制台只做浏览和调试。

   CLI 仍是主要入口：`index` 建索引，`search` 搜索，`browse` 在终端查看记录，`doctor` 检查当前目录索引状态，`serve` 启动本地页面。控制台只展示当前目录图片、配置、索引状态和搜索结果。

   `search` 应支持打开本地结果页，例如 `image-search search "海边" --open`。命令仍先在终端输出匹配结果，然后打开控制台的 `/search?q=海边&limit=...` 页面，让用户用缩略图浏览本次命中图片。结果页不需要保存一次性搜索快照；它使用同一个当前目录配置和 SQLite 索引重新执行查询并渲染结果。这样 URL 可复制、可刷新，也避免引入额外 session 状态。

   如果控制台尚未运行，`search --open` 可以按当前配置临时启动只读本地控制台并打印 URL；如果自动打开浏览器失败，CLI 必须至少打印可访问 URL。所有预览仍必须遵守当前目录单层图片边界，不能因为搜索结果页而放宽路径访问限制。

   备选方案：把 Web 页面做成主产品。拒绝原因：用户明确希望这是终端 CLI 工具，不希望写复杂交互。

6. 模块拆分围绕本地目录索引流程。

   建议模块：

   - `cli.py`: 命令定义和终端输出。
   - `config.py`: 当前目录配置、默认值、加载、保存和路径解析。
   - `scanner.py`: 当前目录单层图片扫描。
   - `embedding.py`: `EmbeddingProvider` 协议、provider registry、模型配置解析和懒加载。
   - `embeddings/`: 具体 provider 实现，例如 `chinese_clip.py`、`open_clip.py`、`siglip.py`、`metadata.py`。
   - `store.py`: `VectorStore` 抽象和 SQLite store 实现。
   - `indexing.py`: 扫描、embedding、写入索引。
   - `search.py`: 查询 embedding 和向量检索。
   - `web.py`: 本地控制台路由，包括搜索结果页和受限图片预览。
   - `templates/`: 服务端渲染 HTML 模板。

## Risks / Trade-offs

- 本地 embedding 模型依赖较大 → 基础 CLI 不应强制安装所有模型依赖；provider 依赖按 optional extra 分组，首次使用缺失依赖时给出明确安装提示；README 明确首次下载或安装成本。
- 不同模型向量维度和语义空间不兼容 → 索引记录和索引元数据必须保存 provider、model 和 dimension；当前配置与已有索引不一致时，`search` 和 `doctor` 必须提示重新索引，不能静默混查。
- GPU/CPU/MPS 设备差异可能影响可用性 → 配置支持 `device = auto|cpu|mps|cuda`，provider 负责能力探测和清晰降级或报错。
- SQLite 向量扩展兼容性可能复杂 → 初始 SQLite store 不依赖扩展；向量以稳定格式保存，先用有界读取 + Python 相似度计算，未来再把 `sqlite-vec` 作为可选加速。
- 图片语义检索速度受模型影响 → index 命令显示进度，避免控制台请求里隐式做重索引。
- 当前目录单层限制可能不满足高级用户 → 保持默认简单，未来再加显式 `--recursive`，本次不做。
- `.image-search.db` 和图片目录绑定 → 这是刻意设计；`doctor` 显示当前目录和数据库路径，避免误操作。

## Migration Plan

1. 定义当前目录级默认配置：图片目录为 `Path.cwd()`，数据库为 `Path.cwd() / ".image-search.db"`。
2. 增加单层图片扫描器，只返回当前目录直接图片文件。
3. 引入 `VectorStore` 抽象，默认实现为当前目录 `.image-search.db` 的 SQLite store。
4. 引入图片 embedding provider 抽象和 provider registry，替换 n-gram 作为默认图片向量来源。
5. 重构 `index`、`search`、`browse`、`doctor`、`serve` 命令，让它们默认作用于当前目录。
6. 更新控制台，让 `/browse` 展示当前目录单层图片和对应索引状态，让 `/search` 展示当前 query 的搜索结果。
7. 更新 README，说明“进入图片目录后运行命令”的工作流。

回滚策略：保留当前 n-gram/Milvus Lite demo 分支或旧实现作为参考；新实现不需要兼容旧 `.data/milvus_images.db`，因为默认存储位置和语义都会变化。

## Open Questions

- 基础安装是否直接包含 Chinese-CLIP 依赖，还是通过 `image-search[chinese-clip]` extra 按需安装？
- 是否保留文本标签 CSV；如果保留，它只做 metadata，还是参与混合检索？

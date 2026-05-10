## Why

当前项目不应该继续朝“图片目录 demo + Milvus Lite”扩展，而应该收紧成一个更轻的本地 CLI 工具：对当前工作目录下的单层图片做向量化，并把索引数据库放在这个目录本身。这样用户进入任意图片目录后就能直接 `index`、`search`、`browse`，不需要理解或管理一个偏重的向量数据库服务。

## What Changes

- 将产品范围收紧为“当前目录单层图片向量化和检索”，默认不递归扫描子目录。
- 将数据库文件放在当前目录下，例如 `.image-search.db`，让每个图片目录自带自己的索引。
- 移除对 Milvus Lite 的强绑定，改为 SQLite 本地文件型向量存储；代码层面保留 `VectorStore` 抽象，但本次默认实现确定为 SQLite。
- 将 embedding 从当前字符 n-gram demo 升级为可插拔模型层，默认使用 OFA-Sys Chinese-CLIP，并支持接入 open_clip/SigLIP 等不同 provider；文件名和标签可以作为辅助文本 metadata。
- 保留 CLI-first 形态，Web 控制台只用于浏览当前目录图片、配置、索引状态和搜索结果；CLI 搜索可打开本地结果页，方便用户浏览命中的图片。
- 控制台浏览图片时必须以当前工作目录的单层图片为准，不展示当前目录之外或子目录内的图片。

## Capabilities

### New Capabilities

- `cli-workflows`: 提供围绕当前目录图片的 `index`、`search`、`browse`、`config`、`doctor`、`serve` 等命令行工作流。
- `local-configuration`: 为当前目录级数据库文件、图片匹配规则、embedding provider、host、port 和默认限制提供本地配置。
- `embedding-providers`: 提供图片/文本 embedding provider 抽象、模型注册、配置解析、依赖检查和向量维度兼容性规则。
- `sqlite-vector-store`: 提供当前目录 `.image-search.db` SQLite 存储、schema 管理、向量写入、查询、列表、统计和重置能力。
- `admin-console`: 提供轻量本地 Web 控制台，用于浏览当前目录图片、索引状态、配置和搜索/调试信息。
- `storage-inspection`: 支持从 CLI 和 Web 上下文只读检查当前目录的本地向量索引和记录。

### Modified Capabilities

无。

## Impact

- 影响代码：`src/image_search/` 会从当前单文件实现拆分成多个更聚焦的模块。
- 影响 CLI：`image-search` 命令会成为主要入口，并默认作用于当前工作目录。
- 影响 Web UI：`serve` 继续存在，但页面定位为当前目录的本地管理/浏览控制台；`search --open` 会打开当前搜索的本地结果页。
- 影响依赖：预计会增加 CLI/Web 依赖，例如 `typer`、`fastapi`、`jinja2`、`uvicorn`；图片 embedding 依赖应按 provider 分组为可选 extra，避免基础 CLI 强制安装重模型依赖。
- 影响存储：默认不再以 Milvus Lite 为核心，改成本地目录内的 SQLite `.image-search.db` 索引文件。
- 影响索引语义：从文件名/标签 n-gram 检索升级为可配置的图片内容向量检索；索引记录需要保存 provider、model、向量维度等信息，避免不同模型向量混用。

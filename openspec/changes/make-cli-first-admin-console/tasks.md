## 1. 依赖和配置

- [x] 1.1 确定 SQLite 为默认本地向量存储；优先使用 Python 标准库 `sqlite3`，避免本次引入 LanceDB 或强制 SQLite 向量扩展依赖。
- [x] 1.2 增加图片 embedding provider 抽象和 provider registry；默认支持 Chinese-CLIP，并为 open_clip/SigLIP/metadata fallback 预留注册入口。
- [x] 1.3 增加 CLI 和 Web 控制台依赖，包括 Typer、FastAPI、Jinja2 和 Uvicorn。
- [x] 1.4 创建配置模型，内置当前工作目录、当前目录 `.image-search.db`、图片匹配扩展名、embedding provider/model/device/batch_size、host、port 和结果限制。
- [x] 1.5 实现本地配置加载和保存；相对路径按当前工作目录或配置文件所在目录解析，并在输出中显示解析后路径。

## 2. 当前目录图片扫描

- [x] 2.1 创建 `scanner.py`，只扫描当前工作目录下的单层图片文件。
- [x] 2.2 支持常见图片扩展名：`.jpg`、`.jpeg`、`.png`、`.webp`、`.gif`、`.bmp`、`.avif`、`.svg`。
- [x] 2.3 确保扫描器不递归进入子目录，也不返回当前目录之外的图片。
- [x] 2.4 为每张图片生成稳定 id、绝对路径、相对文件名、文件名文本和可选标签 metadata。

## 3. Embedding 和向量存储

- [x] 3.1 创建 `embedding.py`，定义 `EmbeddingProvider` 协议、`EmbeddingConfig`、provider registry、provider 创建和依赖缺失错误。
- [x] 3.2 实现默认 `chinese_clip` provider，默认模型为 `OFA-Sys/chinese-clip-vit-base-patch16`，支持图片 embedding、中文/英文文本 query embedding、批量大小、device auto/cpu/mps/cuda 和模型描述信息。
- [x] 3.3 将当前 n-gram embedder 降级为可选 metadata fallback provider 或移除默认使用；fallback 必须明确标识不是真正图片内容语义检索。
- [x] 3.4 增加模型维度和索引兼容性检查；已有索引的 provider/model/dimension 与当前配置不一致时提示重新索引。
- [x] 3.5 创建 `store.py`，定义 `VectorStore` 抽象和 `SQLiteVectorStore`，覆盖建库、upsert、search、list、stats 和 reset。
- [x] 3.6 实现 SQLite schema，将向量和 metadata 写入当前目录 `.image-search.db`。
- [x] 3.7 SQLite store 初始搜索使用有界读取和 Python cosine/dot product 计算，向量以 float32 BLOB 或等价稳定格式保存。
- [x] 3.8 存储记录必须包含 id、文件名、绝对路径、相对文件名、mtime、size、embedding provider、embedding model、embedding 维度和 metadata。

## 4. CLI 工作流

- [x] 4.1 用 Typer 替换 `argparse` 命令接线，同时保留 `index`、`search` 和 `serve` 命令名。
- [x] 4.2 修改 `index`，默认向量化当前工作目录下的单层图片，并把索引写到当前目录 `.image-search.db`。
- [x] 4.3 修改 `search`，默认从当前目录 `.image-search.db` 查询，并返回匹配图片路径和分数。
- [x] 4.4 为 `search` 增加 `--open` 选项，打开当前 query 的本地搜索结果页；浏览器打开失败时打印 URL。
- [x] 4.5 `search --open` 在控制台未运行时可以启动当前目录的本地只读控制台，URL 必须包含 query 和 limit。
- [x] 4.6 增加 `browse` 命令，在终端列出当前目录索引记录和向量摘要。
- [x] 4.7 增加 `doctor` 命令，检查当前目录、图片数量、数据库文件、embedding provider 和索引状态。
- [x] 4.8 增加 `config providers` 或等价命令，列出已注册 embedding provider、默认模型、安装状态和可用设备。
- [x] 4.9 确保 `image-search --help` 列出 `index`、`search`、`browse`、`config`、`doctor` 和 `serve`。

## 5. 管理控制台

- [x] 5.1 用 FastAPI 路由替换当前 `http.server` 实现。
- [x] 5.2 增加 Jinja2 模板，包括共享 layout、home/status、search、browse 和 config 页面。
- [x] 5.3 控制台首页显示当前工作目录、数据库路径、图片数量、索引记录数、embedding provider/model/dimension/device 和 store backend。
- [x] 5.4 `/browse` 只展示当前目录单层图片，并显示每张图片是否已经索引。
- [x] 5.5 `/browse` 图片预览必须从当前工作目录读取，禁止访问当前目录之外或子目录内的文件。
- [x] 5.6 实现 `/search` 结果页，支持从 query string 读取 `q` 和 `limit`，查询当前目录索引并展示匹配图片缩略图、文件名、相对路径和分数。
- [x] 5.7 搜索结果页的图片预览必须复用当前目录受限图片访问逻辑，禁止访问当前目录之外或子目录内的文件。
- [x] 5.8 控制台页面保持服务端渲染 HTML，不依赖 React、Vue 或 SPA bundle。

## 6. 文档和验证

- [x] 6.1 更新 README，说明“进入图片目录后运行 `image-search index`”的目录级工作流。
- [x] 6.2 文档说明默认只扫描当前目录单层图片，数据库文件默认写入当前目录 `.image-search.db`。
- [x] 6.3 文档说明默认 embedding provider/model、首次安装/下载成本、模型缓存位置、可选 extra，以及如何切换 provider/model/device。
- [x] 6.4 增加或更新测试，覆盖 provider registry、非法 provider、缺失依赖提示、维度不兼容提示、SQLite schema、SQLite store list/search/reset、`search --open` URL 生成、`/search` 页面、单层扫描、当前目录数据库路径、越界图片访问拒绝和 doctor 状态。
- [ ] 6.5 验证 `uv run image-search index` 在当前示例目录生成本地索引文件。
- [x] 6.6 验证 `uv run image-search browse --limit 20` 只显示当前目录单层图片记录。
- [ ] 6.7 验证 `uv run image-search search "海边"` 返回当前目录中的匹配图片。
- [ ] 6.8 验证 `uv run image-search search "海边" --open` 打开或打印当前目录搜索结果页 URL。
- [ ] 6.9 验证 `uv run image-search serve` 启动控制台，并且 `/browse` 只渲染当前目录单层图片。

## ADDED Requirements

### Requirement: SQLite 默认本地向量存储
系统 SHALL 使用当前目录下的 SQLite 数据库文件作为默认本地向量索引。

#### Scenario: 用户建立索引
- **WHEN** 用户运行 `image-search index`
- **THEN** 系统在当前工作目录创建或更新 `.image-search.db`

#### Scenario: 用户查看配置
- **WHEN** 用户运行 `image-search config show`
- **THEN** 输出显示 store backend 为 `sqlite`

### Requirement: SQLite store 管理 schema
系统 SHALL 在 SQLite 数据库中管理索引元数据、图片记录、embedding 模型身份和向量数据。

#### Scenario: 初始化数据库
- **WHEN** 当前目录没有 `.image-search.db` 且用户运行 `image-search index`
- **THEN** 系统创建所需 SQLite schema，包括索引元数据表和图片记录表

#### Scenario: 写入图片记录
- **WHEN** 图片 embedding 写入 SQLite store
- **THEN** 记录包含文件信息、embedding provider、embedding model、embedding dimension、metadata 和向量数据

### Requirement: SQLite store 支持核心操作
系统 SHALL 通过 `VectorStore` 抽象提供 SQLite 实现的 upsert、search、list、stats 和 reset 操作。

#### Scenario: 搜索当前目录索引
- **WHEN** 用户运行 `image-search search "beach"`
- **THEN** 系统从当前目录 SQLite 索引读取候选向量，计算相似度，并返回排序后的匹配图片

#### Scenario: 浏览索引记录
- **WHEN** 用户运行 `image-search browse --limit 20`
- **THEN** 系统从 SQLite store 返回最多 20 条当前目录索引记录

#### Scenario: 重置索引
- **WHEN** 用户运行重置索引的命令或流程
- **THEN** 系统清空或重建当前目录 SQLite 索引，而不影响图片文件

### Requirement: SQLite store 不强制依赖向量扩展
系统 SHALL 在初始实现中不强制依赖 SQLite 向量扩展。

#### Scenario: 没有安装 sqlite-vec
- **WHEN** 用户运行 `image-search index` 或 `image-search search`
- **THEN** 系统仍可使用 SQLite store 保存向量并通过本地相似度计算完成搜索

#### Scenario: 未来启用向量扩展
- **WHEN** 后续实现加入 SQLite 向量扩展加速
- **THEN** 外部 CLI、Web 和 `VectorStore` 调用接口保持兼容

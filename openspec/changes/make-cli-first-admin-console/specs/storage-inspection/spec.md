## ADDED Requirements

### Requirement: 存储检查使用当前目录索引
系统 SHALL 为 CLI browse、CLI doctor 和管理控制台 browse 视图使用当前工作目录下的本地索引。

#### Scenario: CLI 和 Web 检查同一个目录索引
- **WHEN** 用户在同一目录运行 `image-search browse` 并打开 `/browse`
- **THEN** 两个界面都读取当前目录的同一个本地索引文件，并暴露相同的核心记录字段

### Requirement: 记录检查包含图片和向量摘要
系统 SHALL 在记录检查中展示图片文件信息、embedding 模型信息和向量摘要。

#### Scenario: 用户检查一条记录
- **WHEN** 已存储记录包含图片 embedding
- **THEN** 检查输出包含文件名、相对路径、mtime、size、embedding provider、embedding model、向量维度，以及少量非零 index/value 对预览

### Requirement: 缺失索引时优雅处理
系统 SHALL 在当前目录索引文件缺失时不崩溃。

#### Scenario: 用户索引前浏览
- **WHEN** 当前目录没有 `.image-search.db` 或等价索引文件，且用户运行 `image-search browse`
- **THEN** 系统报告当前目录没有索引记录，并建议运行 `image-search index`

### Requirement: 检查读取有界
系统 SHALL 对记录检查强制有界 limit，避免无意读取大量数据。

#### Scenario: 用户请求过多记录
- **WHEN** 用户请求的 browse limit 超过支持的最大值
- **THEN** 系统将 limit 截断到支持的最大值，并只报告对应数量的记录

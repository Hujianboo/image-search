## ADDED Requirements

### Requirement: 当前目录级配置
系统 SHALL 支持当前目录级配置，用于保存本地数据库文件名、图片扩展名匹配规则、embedding provider、embedding model、embedding device、embedding batch size、store backend、host、port 和默认结果限制。

#### Scenario: 用户初始化配置
- **WHEN** 用户运行 `image-search config init`
- **THEN** 如果配置文件不存在，系统在当前目录写入包含默认值的配置文件

#### Scenario: 用户查看配置
- **WHEN** 用户运行 `image-search config show`
- **THEN** 输出包含当前工作目录、数据库路径、embedding provider、embedding model、embedding device、store backend 和图片匹配规则

#### Scenario: 默认 store backend
- **WHEN** 用户没有指定 store backend
- **THEN** 系统使用 `sqlite` 作为 store backend

#### Scenario: 默认 embedding 模型
- **WHEN** 用户没有指定 embedding provider 和 embedding model
- **THEN** 系统使用 `chinese_clip` provider 和 `OFA-Sys/chinese-clip-vit-base-patch16` model

### Requirement: 默认数据库在当前目录
系统 SHALL 默认将索引数据库放在当前工作目录下。

#### Scenario: 用户没有指定数据库路径
- **WHEN** 用户运行 `image-search index`
- **THEN** 系统将索引写入当前目录的 SQLite 数据库文件 `.image-search.db`

### Requirement: 配置加载使用确定性优先级
系统 SHALL 按照命令行 flag、然后当前目录配置文件、最后内置默认值的顺序解析设置。

#### Scenario: CLI flag 覆盖配置
- **WHEN** 配置文件设置 `limit = 20`，且用户运行 `image-search search beach --limit 5`
- **THEN** 当前命令使用 `5` 作为结果限制

### Requirement: 非法配置给出清晰失败信息
系统 SHALL 在配置值非法时给出可操作的错误信息。

#### Scenario: Embedding provider 非法
- **WHEN** 配置文件包含不支持的 embedding provider
- **THEN** 系统报告非法 provider，并说明可用 provider

#### Scenario: Embedding model 非法
- **WHEN** 配置文件包含当前 provider 不支持的 embedding model
- **THEN** 系统报告非法 model，并说明该 provider 的默认 model 或可用 model 来源

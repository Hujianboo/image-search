## ADDED Requirements

### Requirement: CLI 默认作用于当前目录
系统 SHALL 将当前工作目录作为默认图片目录，并让主要 CLI 工作流围绕当前目录的单层图片运行。

#### Scenario: 用户索引当前目录
- **WHEN** 用户在一个图片目录中运行 `image-search index`
- **THEN** 系统只向量化当前目录下的直接图片文件

#### Scenario: 用户查看可用命令
- **WHEN** 用户运行 `image-search --help`
- **THEN** 输出列出 `index`、`search`、`browse`、`config`、`doctor` 和 `serve`

### Requirement: CLI 不递归扫描子目录
系统 SHALL 默认不递归扫描子目录。

#### Scenario: 当前目录存在子目录图片
- **WHEN** 当前目录和子目录都包含图片，且用户运行 `image-search index`
- **THEN** 系统只索引当前目录直接图片，不索引子目录图片

### Requirement: CLI search 查询当前目录索引
系统 SHALL 让 `search` 命令默认查询当前目录下的本地索引文件。

#### Scenario: 用户搜索图片
- **WHEN** 用户运行 `image-search search "海边"`
- **THEN** 输出包含当前目录索引中匹配图片的文件名、路径和相似度分数

### Requirement: CLI search 可打开本地结果页
系统 SHALL 支持通过 `search --open` 打开当前搜索的本地 Web 结果页。

#### Scenario: 用户打开搜索结果页
- **WHEN** 用户运行 `image-search search "海边" --open --limit 20`
- **THEN** 系统输出 CLI 搜索结果，并打开或打印包含 query 和 limit 的本地 `/search` URL

#### Scenario: 控制台尚未运行
- **WHEN** 用户运行 `image-search search "海边" --open` 且当前目录控制台尚未运行
- **THEN** 系统启动当前目录的本地控制台或打印可用于启动/访问搜索结果页的 URL

#### Scenario: 浏览器打开失败
- **WHEN** 系统无法自动打开浏览器
- **THEN** CLI 输出可复制的搜索结果页 URL

### Requirement: CLI browse 输出当前目录记录
系统 SHALL 提供 `browse` 命令，让用户不启动 Web 控制台也能查看当前目录索引记录。

#### Scenario: 用户从终端浏览记录
- **WHEN** 用户运行 `image-search browse --limit 20`
- **THEN** 输出包含最多 20 条当前目录索引记录的 id、文件名、相对路径、metadata 和向量摘要

### Requirement: CLI doctor 报告当前目录健康状态
系统 SHALL 提供 `doctor` 命令，用于检查当前目录图片数量、数据库文件、embedding provider、store backend 和索引状态。

#### Scenario: 当前目录尚未索引
- **WHEN** 当前目录存在图片但没有本地索引文件，且用户运行 `image-search doctor`
- **THEN** 输出提示当前目录尚未索引，并建议运行 `image-search index`

### Requirement: CLI 可检查 embedding provider
系统 SHALL 提供命令列出当前可用 embedding provider 和模型接入状态。

#### Scenario: 用户查看 provider 列表
- **WHEN** 用户运行 `image-search config providers`
- **THEN** 输出包含 provider id、默认 model、是否已安装依赖、支持的输入类型和可用设备提示

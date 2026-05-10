## ADDED Requirements

### Requirement: 控制台从当前目录启动
系统 SHALL 通过 `serve` 命令，使用当前工作目录和配置的 host/port 启动本地管理控制台。

#### Scenario: 用户启动控制台
- **WHEN** 用户在图片目录运行 `image-search serve`
- **THEN** 系统在配置的 host 和 port 启动控制台，并打印访问 URL 和当前工作目录

### Requirement: 控制台展示当前目录状态
管理控制台 SHALL 展示当前工作目录、数据库路径、单层图片数量、索引记录数、embedding provider、embedding model、embedding dimension、embedding device 和 store backend。

#### Scenario: 用户打开控制台首页
- **WHEN** 用户打开控制台首页
- **THEN** 页面显示当前目录和本地索引状态

### Requirement: 控制台只浏览当前目录单层图片
管理控制台 SHALL 提供 browse 页面，用于浏览当前目录下的直接图片文件，并显示对应索引状态。

#### Scenario: 用户打开 browse 页面
- **WHEN** 用户打开 `/browse`
- **THEN** 页面显示当前目录单层图片的缩略图、文件名、路径、索引状态和向量摘要

### Requirement: 控制台展示搜索结果页
管理控制台 SHALL 提供搜索结果页，用于浏览当前 query 命中的当前目录图片。

#### Scenario: 用户打开搜索结果页
- **WHEN** 用户打开 `/search?q=海边&limit=20`
- **THEN** 页面显示 query、匹配图片缩略图、文件名、相对路径和相似度分数

#### Scenario: 搜索结果页无 query
- **WHEN** 用户打开 `/search` 且没有提供 query
- **THEN** 页面显示搜索表单和空结果状态，不隐式执行索引或搜索

#### Scenario: 搜索结果页使用当前目录索引
- **WHEN** 用户打开 `/search?q=海边`
- **THEN** 服务端只查询当前工作目录的本地索引文件

### Requirement: 控制台禁止访问目录外图片
管理控制台 MUST NOT 提供当前工作目录之外或子目录内图片的预览访问。

#### Scenario: 用户请求目录外图片
- **WHEN** 浏览器请求当前目录之外或子目录内的图片路径
- **THEN** 服务端拒绝请求并返回错误状态

### Requirement: 控制台保持服务端渲染
管理控制台 SHALL 使用服务端渲染模板，并且 MUST NOT 依赖前端应用框架。

#### Scenario: 用户加载没有 JavaScript 应用 bundle 的控制台
- **WHEN** 浏览器请求控制台页面
- **THEN** 服务端返回完整 HTML 页面，并且页面不需要加载 React、Vue 或类似 SPA bundle 也可使用

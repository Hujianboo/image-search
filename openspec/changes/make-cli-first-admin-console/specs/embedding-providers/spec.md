## ADDED Requirements

### Requirement: Embedding provider 抽象
系统 SHALL 通过统一的 embedding provider 抽象生成图片和文本查询向量，索引、搜索、CLI 和 Web 控制台不得直接依赖具体模型库。

#### Scenario: 索引流程使用 provider 抽象
- **WHEN** 用户运行 `image-search index`
- **THEN** 索引流程通过配置创建 embedding provider，并调用 provider 的图片 embedding 能力

#### Scenario: 搜索流程使用同一向量空间
- **WHEN** 用户运行 `image-search search "beach"`
- **THEN** 搜索流程使用当前配置的同一 provider/model 生成文本查询向量

### Requirement: Provider registry
系统 SHALL 提供 provider registry，用于注册、发现和创建不同 embedding provider。

#### Scenario: 创建已注册 provider
- **WHEN** 配置包含 `embedding.provider = "chinese_clip"`
- **THEN** 系统从 registry 创建 Chinese-CLIP provider，而不是在 CLI 或索引流程中硬编码模型实现

#### Scenario: 使用默认 provider
- **WHEN** 用户没有指定 embedding provider 或 embedding model
- **THEN** 系统使用 `chinese_clip` provider 和 `OFA-Sys/chinese-clip-vit-base-patch16` model

#### Scenario: 创建未知 provider
- **WHEN** 配置包含未注册 provider
- **THEN** 系统失败并列出已注册 provider id

### Requirement: Provider 描述信息
每个 embedding provider SHALL 暴露 provider id、model id、向量维度、支持的输入类型、设备、依赖状态和简短说明。

#### Scenario: doctor 展示模型状态
- **WHEN** 用户运行 `image-search doctor`
- **THEN** 输出包含当前 provider、model、dimension、device 和依赖/缓存状态

#### Scenario: config providers 展示可用模型层
- **WHEN** 用户运行 `image-search config providers`
- **THEN** 输出包含每个已注册 provider 的描述信息和安装状态

### Requirement: Provider 依赖按需加载
系统 SHALL 懒加载 provider 的重依赖，并在缺失依赖时给出可操作安装提示。

#### Scenario: Chinese-CLIP 依赖未安装
- **WHEN** 用户选择 chinese_clip provider 但环境缺少所需依赖
- **THEN** 系统失败并提示安装对应 optional extra 或依赖包

#### Scenario: metadata fallback 不需要模型依赖
- **WHEN** 用户选择 metadata fallback provider
- **THEN** 系统不下载或加载图片语义模型，并明确标识该模式只使用文件名/标签信息

### Requirement: 索引元数据记录模型身份
系统 SHALL 在索引级元数据和每条记录中保存 embedding provider、model 和 dimension。

#### Scenario: 写入索引记录
- **WHEN** 图片 embedding 写入本地索引
- **THEN** 记录包含 embedding provider、embedding model 和 embedding dimension

#### Scenario: 当前配置与索引模型不兼容
- **WHEN** 当前配置的 provider/model/dimension 与已有索引元数据不一致
- **THEN** `search` 和 `doctor` 报告模型不兼容，并建议重新运行 `image-search index`

### Requirement: Provider 支持设备配置
系统 SHALL 支持通过配置选择 embedding device，并允许 provider 对不可用设备给出清晰错误或降级说明。

#### Scenario: 自动选择设备
- **WHEN** 配置使用 `embedding.device = "auto"`
- **THEN** provider 根据本机能力选择可用设备，并在描述信息中报告最终设备

#### Scenario: 指定设备不可用
- **WHEN** 用户指定不可用的 embedding device
- **THEN** 系统报告设备不可用，并说明可用设备或建议使用 `auto`

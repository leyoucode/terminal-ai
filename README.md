# Terminal AI

通过自然语言描述生成终端命令的 Alfred Workflow，调用本地 Ollama 模型，保护隐私，离线可用。

## 前置要求

- [Alfred](https://www.alfredapp.com/)（需要 Powerpack 许可证）
- [Ollama](https://ollama.ai/) 已安装并运行
- 下载模型：`ollama pull qwen2:7b`

## 安装

1. 双击 `Terminal AI.alfredworkflow` 文件安装
2. 或者将 `terminal-ai` 目录手动导入 Alfred

## 使用方法

### 生成命令

在 Alfred 中输入 `cmd` + 自然语言描述：

```
cmd 查找大于100MB的文件
cmd 统计当前目录下所有python文件的行数
cmd 压缩整个项目目录
cmd 查看占用8080端口的进程
cmd 批量重命名jpg文件添加日期前缀
```

等待 2-5 秒，将显示 2-3 个备选命令，带有风险标识：

- 🟢 **safe** — 只读/查询操作，无风险
- 🟡 **caution** — 修改操作，需注意
- 🔴 **danger** — 破坏性操作，请谨慎

选中命令后自动复制到剪贴板。

### 查看历史

```
cmd history
```

显示最近生成过的命令列表，选中即可复制。最多保存 100 条记录。

## 配置

在 Alfred Workflow 设置中可以修改以下环境变量：

| 变量 | 默认值 | 说明 |
|------|--------|------|
| `OLLAMA_URL` | `http://localhost:11434` | Ollama 服务地址 |
| `OLLAMA_MODEL` | `qwen2:7b` | 使用的模型名称 |

### 更换模型

如果要使用其他模型，先拉取模型再修改配置：

```bash
ollama pull llama3:8b
# 然后在 Alfred Workflow 设置中将 OLLAMA_MODEL 改为 llama3:8b
```

## 故障排除

| 问题 | 解决方法 |
|------|----------|
| 显示"Ollama 未运行" | 运行 `ollama serve` 启动服务 |
| 模型不存在 | 运行 `ollama pull qwen2:7b` 下载模型 |
| 响应格式异常 | 尝试更换模型或重新描述需求 |
| 响应很慢 | 首次加载模型需要较长时间，后续会更快 |

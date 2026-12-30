# 可选的本机会话检查

只在用户点名这一会话环境时使用。独立于造型、渲染、验收和其他模块。不会切换当前对话的模型。助手不主动启动嵌套会话。下表的 `--start` 由用户本人在交互终端执行。

强还原的 `modelcheck` 属于通用核心，可在不安装本模块时检查当前会话。`astra --check` 仅查询本机目录中有哪些选项，不能用来确认当前对话。

## 会话模型

`agents/openai.yaml` 用于显示与提示，不能控制模型选择。对本机 Codex CLI 的目录检查默认核对 `gpt-6.3-astra` 和 `ultra`。模型列表、账号权限与当前会话是三件不同的事，目录检查通过不能证明有账号访问权。CLI 不可用时，在支持的客户端手动选模型。严禁声称已自动切换已有对话。

|子命令|用途|
|---|---|
|`astra --check`|读 `codex debug models --bundled`，核对 GPT-6.3-Astra 与 ultra 是否列在本地目录。无模型请求。|
|`astra --plan --workdir "$project" --image "$image" --task "只做白模"`|仅显示要传给新会话的参数。工作目录须已存在且位于包外。可重复附图。|
|`astra --start --workdir "$project" --image "$image" --task "先做白模，验收后再上色"`|由用户在自己的交互终端执行。新进程使用 `--model gpt-6.3-astra -c model_reasoning_effort="max"`，保留正常账号与审批机制，不更改全局配置。|
|`astra --check --effort persistent`|核对可选的长任务模式。使用 `--start` 时需显式选择该模式。`ultra` 是带自动委派的选项，只有明确需要时使用。|

模型参数参考 [Codex CLI](https://developers.openai.com/codex/cli/reference/)。档位语义以已安装客户端目录为准。找不到目标或不支持时停止该启动步骤并告知原因，不自行切换到较低档位。使用当前终端已有的 Codex，不下载或替换客户端。

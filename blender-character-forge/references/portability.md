# 运行、迁移与展台

高精度人物展示先读[精细展台](studio.md)。已核对的 atelier 彩模和配方副本用 `studio`，通用项目或多人物组合用下文的 `show`。

## 把 Skill 带到另一台电脑

使用安装包中的整个 `blender-character-forge` 目录。`SKILL.md`、`agents`、`assets`、`references` 和 `scripts` 必须同级。通用包不带曾用的参考图、工程、成品模型、账号、密钥、插件二进制或 Blender 安装程序。包内样图由本版代码直接生成。

1. 准备支持本地工具与看图的 Codex，以及带 Cycles 的完整桌面版 Blender。优先复用创作端版本。安装和建模脚本只依赖 Blender 自带的 Python、NumPy 与标准库。不要用 `pip` 安装 `bpy` 来替代 Blender。默认渲染和展台不调用第三方网络服务，Codex 推理仍需可用账号。
2. 在解压后的 Skill 目录，用[主入口](../SKILL.md)的函数执行 `check`、`doctor`、`install --plan`。新装用 `install`，覆盖已安装同名版本用 `install --upgrade`。默认沿用可识别的单一旧目录。全新安装优先放在 `~/.agents/skills`。如有多个同名目录，先区分当前用户、项目和旧版目录，再传 `--root "$skills"` 指向父目录。检查实际打印的安装路径和备份，不要在同一个搜索范围内同时保留两个生效副本。
3. 可以直接复制完整目录到当前客户端支持的用户技能目录。已有同名目录不要合并文件。一个版本一个目录。用安装器升级会把原目录移到技能搜索范围外的 `backups/character-forge`。恢复时先把正在使用的版本移至独立备份，再原样放回需要的那份目录。
4. 新开会话，选择 GPT-6.3 Astra 的最高推理深度，附图并输入 `$blender-character-forge 按这张图做可编辑角色，先验收灰白白模，再做同形彩模。` 旧对话可能仍保留以前的技能说明。

[Codex 技能说明](https://developers.openai.com/codex/skills/)介绍目录发现和调用。

## 会话模型

`agents/openai.yaml` 用于显示与提示，不能控制模型选择。启动器使用本机当前 Codex CLI 的模型目录识别 `gpt-6.3-astra` 和 `max`。模型列表、账号权限与当前会话是三件不同的事，目录检查通过不能证明有账号访问权。CLI 不可用时，在支持的客户端手动选模型。严禁声称已自动切换已有对话。

|子命令|用途|
|---|---|
|`astra --check`|读 `codex debug models --bundled`，核对目标模型与推理强度。无模型请求。|
|`astra --plan --workdir "$project" --image "$image" --task "只做白模"`|仅显示要传给新会话的参数。工作目录须已存在且位于包外。可重复附图。|
|`astra --start --workdir "$project" --image "$image" --task "先做白模，验收后再上色"`|由用户在自己的交互终端执行。新进程使用 `--model gpt-6.3-astra -c model_reasoning_effort="max"`，保留正常账号与审批机制，不更改全局配置。|
|`astra --check --effort persistent`|核对可选的长任务模式。使用 `--start` 时需显式选择该模式。`ultra` 是带自动委派的选项，只有明确需要时使用。|

模型参数参考 [Codex CLI](https://developers.openai.com/codex/cli/reference/)。档位语义以已安装客户端目录为准。找不到目标或不支持时停止该启动步骤并告知原因，不自行切换到较低档位。使用当前终端已有的 Codex，不下载或替换客户端。

## 自检与资源

- Windows 可在目录中执行 `& .\scripts\run.ps1 doctor`，macOS/Linux 用 `bash scripts/run.sh doctor`。`--blender` 接受程序、安装目录或 macOS 应用包。也可把 `BLENDER_BIN` 指向实际程序。多个版本并存时显式指定。Windows 识别常用安装盘，macOS 识别应用目录，Linux 优先找路径中的 `blender`。
- 若脚本运行策略限制 PowerShell，不需要改系统策略。用可用的 Python 3.10+ 运行 `python -I -B -X utf8 scripts/portable_check.py` 和 `python -I -B -X utf8 scripts/workflow.py doctor --blender "$exe"`。Blender 本身也能执行 `blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/workflow.py -- doctor`，非标准路径先设置 `BLENDER_BIN`。建模与渲染使用独立后台进程，不接管已打开的场景。
- `check` 核查包清单、模块关系、语法、链接和路径模拟。`doctor` 启动真实 Blender 检查接口。首次换机推荐 `demo --recipe frost --out "$sample" --views "front,portrait,back" --size 720 --samples 8`。另两组重点测试为 `street` 与 `stereo`。输出两份 `.blend`、PNG、配置和 `proof.json`。核对重开误差、两套造型、两侧嘴角、发梢和衣料。只测几何可用 `--views none`。样例不会填写正式评审。
- 自动尝试可用的 GPU，找不到时走 CPU。显卡驱动错误、显存不足时显式传 `--device cpu` 并为新的渲染目录预留时间。设备值可选 `auto / cpu / optix / cuda / hip / metal / oneapi`。机器资源紧张就一次建一人，先降低预览分辨率和采样，避免在不同轮次中改变发丝密度、种子、建模线程或灯光来省时间。CPU 也需要足够内存。
- 本版八个起点约有 560 万至 1,150 万个求值三角面。单份工程包含多轮场景和高清图，宜预留数 GB 可写空间。在盘符根目录之下选简短的项目路径，路径含中文或空格要加引号。磁盘不足时另选临时目录或工作盘，保留已签文件。

## 三种交接方式

|目的|带走的内容|
|---|---|
|在另一台电脑做新角色|整个 Skill 加上新参考图。无需旧工程。|
|只打开或审核现有成品|整个 `final` 目录，可改名。目标机执行 `verify --folder "$out"`。使用同版或兼容的较新 Blender 打开场景。|
|继续原项目迭代|复制相同版本 Skill 和完整工作目录，分开放置，保留全部相对路径和文件字节。先 `status`，不要改历史。旧版签过的项目续作应使用相应版本。|

已签收的 `atelier` 模型还可以导出单独的、可复建的配方。使用原始创作版本执行下面的命令。跨机时只需复制 `$recipe` 到另一台有同版 Skill 的电脑。`$result` 是新的输出目录。

```powershell
Invoke-CharacterForge bundle --job "$job" --out "$recipe"
Invoke-CharacterForge rebuild --source "$recipe" --check
Invoke-CharacterForge rebuild --source "$recipe" --out "$result" --trust-code --views "front,portrait,back"
```

- 仅对亲自核对过的、可信的源代码使用 `--trust-code`。配方含可执行 Python、文字描述、测量、参数和可重建形体的数据。它不会复制原始图片、旧作品库和渲染历史。分享前仍须人工检查设计和隐私。哈希只能验证完整性。
- 默认导出逐顶点对照数据。`comparison.json` 同时报告原始几何摘要是否相同、每个命名部件的顶点误差和有向面一致性。跨版本允许面片的循环起点不同，不能反转朝向、改连边或换顶点。每个顶点三维误差不得超过原高度的百万分之一。`--strict` 要求原始摘要也完全相同。`bundle --code-only` 省掉坐标对照文件，此时只接受摘要一致的结果。
- 配方只支持单层、自包含的 Python 部件工程。重建副本没有签审资格，颜色与光照还要看图。跨版本、硬件或降噪器可能产生画面差异。修改后重新交付，回到原工程复审。

## 展台

`show --source "$out" --label "角色名" --out "$html" --steps 16 --size 960 --samples 12 --cache "$cache"`。`$html` 为未使用的 HTML 路径，`$cache` 是单独的帧缓存。按顺序重复 `--source` 和 `--label` 可放 1 至 8 人。名称唯一，每位角色至少有一个共同外观。仅当所有输入都是 `demo` 目录时加 `--calibration`，页面会标明校准用途。

- 默认从校验过的场景用 Cycles 渲染环绕帧、俯视和仰视，打成可离线打开的单文件。人物保持灰白、淡彩和彩模的同一轮廓，白模任务只给白模。支持单人、双人、全部同框、拖动和缩放。双人桌面全身约占画面高度 55%，按视觉中线居中，小屏受可用宽度约束。方向为预渲染离散帧，不能任意改变三维相机或编辑网格。
- 用户要求真正实时旋转时，另有可信的 [Blender Forma](https://github.com/anchen9808-cyber/blender-forma) 安装才加 `--forma "$forma"`。传入包含 `scripts/forma.py` 的目录。该分支使用本机 glTF 导出器和 WebGL。工具在新页面中恢复衣物磨损的底色、统一灰白材质和双人取景，不修改插件目录与场景。若外部查看器接口变化，可指定 `--forma-original` 保留插件原样并注明视觉差异。实时减面和光照与 Cycles 成片有差异。`--budget` 是简化目标，实际面数可能更高。多角色优先分组检查资源。
- 发布前实际打开页面，断网检查各外观、正背面、缩放复位、头顶和脚底。校准展台、实时预览、正式成片分别标明。不要把临时网页运行在公开服务器上。

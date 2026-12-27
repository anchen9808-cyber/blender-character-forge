# Blender Character Forge · 2.1.0-rc.1

把角色参考图做成可编辑的 Blender 静态模型。先对照原画检查灰白造型，再给同一套几何上色。适合大头、细发束、表情鲜明、服装有层次的风格化角色。

**[下载建模技能与 Forma 展台 · 12.7 MB](https://github.com/anchen9808-cyber/blender-character-forge/releases/download/v2.1.0-rc.1/blender-character-forge-2.1-RC-with-Forma.zip)**　·　[仅下载建模技能 · 2.8 MB](https://github.com/anchen9808-cyber/blender-character-forge/releases/download/v2.1.0-rc.1/blender-character-forge-2.1-RC.zip)　·　[SHA-256 校验文件](https://github.com/anchen9808-cyber/blender-character-forge/releases/download/v2.1.0-rc.1/SHA256SUMS.txt)

这是预发布版。需要上一版的用户可下载 [1.0.0](https://github.com/anchen9808-cyber/blender-character-forge/releases/tag/v1.0.0)。

## 第一次使用

1. 准备能查看图片、操作本地文件并运行命令的 Codex，以及完整的 [Blender 桌面版](https://www.blender.org/download/)。优先使用本次验证过的 Blender 5.2.5 LTS。
2. 解压双技能包。将 `blender-character-forge` 和 `blender-forma` 两个目录并排放在 Codex 能发现的技能目录中，例如 `~/.agents/skills/`。每个目录内应直接看到 `SKILL.md`。如已安装同名版本，先把旧目录备份到技能搜索路径之外。仅下载建模技能也可以完成建模、出图和原画核对。
3. 新开一个 Codex 会话。建议选 **GPT-6.3 Astra**，推理强度选 **max**。附上角色参考图，再发送下面的请求。

> 用 $blender-character-forge 根据这张图做一个可编辑的 Blender 角色。先做中性灰白模，按正面、侧面和背面核对轮廓，细看眼神、嘴角、发梢和衣料。把原画与建模放在一起给我看，等我确认后再做同形彩模，并用 studio 导出可旋转的 Forma 展台。

若只给了风格参考，先要求创作独立的新角色全身图，再以新图生成设定页。图像生成能力由当前宿主提供。参考图的背面、遮挡处和绝对尺寸可能需要推断。表情与动作设定页不会自动得到骨骼绑定。

## 这一版能做什么

| 任务 | 工作方式 |
|---|---|
| 新角色造型 | 量取眼线、瞳心、下巴和服装宽度，选用 8 种发型和 8 套服装中的部件，再按原图雕刻。支持自定义造型。 |
| 原画核对 | `match` 读取保存的正面相机和测点，制作可叠合原画、初稿、白模和彩模的本地页面。测点误差不能代替目视评审。 |
| 白模与彩模 | 单独交付白模可用 `init --looks clay`。认可白模后用 `paint` 延续设计，`final` 和 `verify` 检查场景、高清图与记录。 |
| 头发与衣料 | 从估计深度和头部方向反推发束引导点，分层梳理发束和游丝。衣料可增加交叉织纹，局部检查袖带和领口的贴合。 |
| 旋转展示 | `studio` 读取已评审的 atelier 彩模或成功复建的副本，用匹配的 Forma 输出实时单人页面。支持白模、淡彩、彩色和局部视角。`show` 提供常规环绕或多角色展示。 |
| 换机复建 | `bundle` 打包项目 Python、参数和可选顶点对照数据。运行 `rebuild --check` 先核对清单。检查代码可信后才用 `--trust-code` 复建。 |

## 自检

在解压后的 `blender-character-forge` 目录运行。Blender 安装在自定义位置时传入 `--blender` 加程序路径。

```powershell
& .\scripts\run.ps1 check
& .\scripts\run.ps1 doctor
& .\scripts\run.ps1 astra --check --effort max
```

macOS 或 Linux 可将命令开头的 `& .\scripts\run.ps1` 换成 `bash scripts/run.sh`。从仓库源码安装单个建模技能，可在仓库根目录先执行 `& .\install.ps1 --plan` 或 `bash install.sh --plan` 查看目标目录。安装入口和配套 Forma 的路径分别见[安装与迁移](blender-character-forge/references/portability.md)和[精细展台](blender-character-forge/references/studio.md)。

`astra --check` 只读取本机模型目录，无法确认账号权限或改变已有对话的模型。需要登录的推理服务由用户的客户端提供。本地建模与出图使用 Blender 随附的 Python、NumPy 和 Cycles。

## 已验证的范围

在一台 Windows 主机上，从全新原画和资产图开始做了一个角色，经过九轮检查与定制修正。使用 5.2.5 LTS 与 OptiX，在独立目录复建，白模和彩模的顶点及拓扑摘要与原模型一致。切换到 4.5.18 LTS 和 CPU 复建，面索引摘要有变化，最大顶点位置差约 0.00024 毫米。

- 已断网检查单人 Forma 网页的旋转、局部视角、三种材质和下载。查看实时网格需要 WebGL 2。展示网格经过简化和烘焙，可能含重复面。继续编辑时优先使用原始分件的 `.blend`。
- 该样例需要针对角色特点重新塑形和调材质。64 个部件组合的解析检查只覆盖装配逻辑。尚未在另一台实体电脑、原生 macOS 或 Linux 上完成同等规模的渲染验证。
- 发行包包含通用代码与校准样张。具体角色的原画、配方、模型及原项目定制的多人展台均未随包发布。双技能包保留了 [Forma 对应版本](https://github.com/anchen9808-cyber/blender-forma/tree/74cc072ee0e71274686eafa8b8485750f3559948/blender-forma)及其组件许可。

[主流程](blender-character-forge/SKILL.md) · [原画与投影核对](blender-character-forge/references/identity-proof.md) · [部件索引](blender-character-forge/references/benchmarks.md) · [评审与交付](blender-character-forge/references/iteration.md) · [开发和复测](tests/README.md)

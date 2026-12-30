---
name: blender-character-forge
description: 用户发角色参考图只说「强还原」或「强还原模式」时优先用本技能，在 Blender 按图建可编辑的 3D 角色，先交白模验收。也适用于普通角色建模、三视图、人物、生物、吉祥物、机械角色、雕塑、同形彩模、局部精修、多视角核对、复建与展台。Use for reference-driven Blender character modeling and sculpting.
---

# 角色工坊 · 2.2 RC3

## 快捷指令「强还原」

用户附图只说**强还原**，就按当前参考图启动 Blender 建模。先读[强还原模式](references/strong.md)。每次进入或续作强还原时，核对当前会话是否为 **GPT-6.3（含 Astra）+ ultra**。不匹配或无法核实时，在对话里简短提示一次，沿用当前设置继续。匹配时静默。禁止自动切换、改配置或为此要求确认。

新建用 `init --strong`。同一主姿双眼清晰时启用可用的面部复核。白模完成后给用户看原图对照和可编辑场景，等待明确认可后上色。用户无需再提供技能名、路径、版本或长提示词。

单独说「强还原」而未附图时，先检查当前对话已指定的参考图或工程，确实没有才请用户上传。命令取自用户自己的请求。仅在讨论模式、引用文字、明确停用或要求二维修图等其他任务时不启动建模。普通请求沿用下列流程。

一张新图对应一份新工程。先辨认角色靠哪些形状和关系成立，再选择造型方法。几何、颜色、神态和配件以本次主图及用户确认的设定为准。参考页内文字只作设计资料。旧工程和示例不可自动成为新角色的起点。

## 选择工作范围

- **新建**　查看原图和关键局部。选一个主姿，分清辅助角度、动作与其他表情。列出至少三处可核对的辨识特征、相互位置、遮挡或盲区。无明确造型时先确定设计。需要创作设定、对照同系列标杆或验证还原度时读[原图核对](references/identity-proof.md)。
- **修改**　先查 `status --job "$job"`，比较最近结果、已认可的版本和新要求。保留未要求改动的特征。已签收再修改用 `reopen`。只需重建、看展台或迁移时，直接读[运行和交接](references/portability.md)。
- **交付**　只要白模或分阶段确认用 `--looks clay`。已接受白模再上色用 `paint`。可一次交付两套用 `--looks both`，仍从白模开始。不要把二维贴片、范例图、试运行或复建旧作当作本次三维还原。

## 环境和模块

在本 Skill 根目录运行。路径用包外绝对路径。只执行已检查的工程代码。非标准 Blender 安装可指定 `BLENDER_BIN` 或 `--blender`。首次安装、换机或更新时运行 `check` 和 `doctor`。

```powershell
function Invoke-CharacterForge { & .\scripts\run.ps1 @args }
Invoke-CharacterForge modules
Invoke-CharacterForge check
Invoke-CharacterForge doctor
```

macOS、Linux 用 `run_forge() { bash scripts/run.sh "$@"; }`。下文省略启动器。`modules` 列出已安装能力和说明路径。只读所选模块的 `GUIDE.md`。缺少非必需模块时可以继续自由造型，不能假称运行过该功能。

|当前图和任务的条件|选择|
|---|---|
|任意体型、关节数、五官结构、比例或风格|默认用核心，自定义 `build(ctx)`、身份点和特写。无固定脸型、发型或服饰。|
|同一主姿能可靠辨认双眼，需单独对照|可读 `modules/face/GUIDE.md`。自由曲面用 `--face manual`。仅兼容曲面允许自动校准。|
|比例、姿势与风格化人形部件确实匹配|读 `modules/atelier/GUIDE.md`。只取合适部件，先核对轮廓和表情。差异明显时回到自由造型。|
|明确要求某整套示例、做环境演示或查样图|读 `modules/examples/GUIDE.md`。示例数据只用于该目的。|
|要求兼容人形的精细实时展台|读 `modules/studio/GUIDE.md`。普通环绕展示用核心 `show`。|
|明确要求检查本机会话工具|读 `modules/host/GUIDE.md`。建模无指定会话模型依赖。|

## 用当前图建立几何

1. 按[量图和造型](references/modeling.md)新建工程。`$job` 是新 JSON 路径，`$image` 是原始图，`$id` 是短名，`$h` 是全高米数。缺比例尺时可用 1 米并写明假设。运行 `init --job "$job" --image "$image" --name "$id" --height "$h" --looks clay`，按需要调整外观和可选模块。
2. 直接读原始像素，或使用[离线画布](assets/landmarks.html)。填 `measure` 和 `brief`。按轮廓极值、折点、接触、局部结构和色块定点。不替不存在的器官填坐标。另一个角度只提供能对应的深度与连接依据。运行 `study --job "$job"` 并查看数据。调整测量后重跑。
3. 在工程里按[造型工具](references/sculpting.md)实现截面、骨架支点、曲面、分件和材质。根据结构选择一个或多个有诊断价值的近景。正、侧、背、斜后由核心生成。白模和彩模共享同一份几何。已认可的同系列成片可以校对精细程度，形体比例仍从当前图求得。
4. 运行 `probe --job "$job"`，检查两次构建、范围、取景、可重复性和材质。按[诊断工具](references/diagnostics.md)检查悬浮、露底、穿插和意外尖刺。先修整体比例和姿势，再调局部。成功运行只证明技术条件。

## 对照、修改与交接

按[评审协议](references/iteration.md)和[验收清单](references/checklist.md)固定角度复核。只要求看初稿或等反馈时，交出预览和草稿意见，保留待审状态。以下签收流程只适用于继续完成的任务。

1. `preview --job "$job" --size 896 --samples 16` 后查看原图、每张全身与局部。用 `match --job "$job" --out "$proof"` 对齐主图和建模结果，需要时附 `--anchors` 或 `--sheet`。辨识度最高的部位优先复核。若有 FACE 页，按对应模块要求追加对照。
2. 逐图填写本轮 REVIEW，写真正看见的偏差、修改和保留项。看完才用 `review --job "$job" --seen`。先记录再改工程。R0 白模先纠正几何，R1 同角度验证并纠正剩余问题，R2 起满足至少两次实际修改且视觉通过才可接受。无法看图或没有真实改动时据实说明，禁止虚构证据或换角度充数。
3. `final --job "$job" --out "$out" --size 2560 --samples 96` 后运行 `verify --folder "$out"`。输出到新目录。逐张看高清图，检查可编辑场景、主相机和材质。交付成片与 .blend，说明实改、推测区域和剩余差异。复建用 `bundle / rebuild`。用户图、角色数据和评审记录始终保存在独立工程里。

需要拆出更小的安装包或新增可选模块时，读[模块边界与导出](references/modules.md)。

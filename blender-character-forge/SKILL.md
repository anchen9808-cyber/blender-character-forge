---
name: blender-character-forge
description: 从任意新角色参考图、三视图或设定稿在 Blender 中重建可编辑的静态三维角色。适用于要求图生模型、精细白模、彩模、潮玩、四视图、表情与头发精修、高清渲染和按反馈迭代的任务。独立从当前图片测量，使用项目专用的 Python 建模代码和逐轮看图纠偏。需要可运行的 Blender 和能检查图像的执行者。
---

# 从图到可编辑角色

目标是把**当前参考图**的造型、表情、材质和零件关系做成可旋转检查的三维资产。在项目目录编写新模型，执行脚本，亲自逐图比较，至少做两次可验证的改模，再交付。不能拿概念图、平面投影、渲染成功或面数代替质量验收。此包没有角色、历史工程、调用记录和外部推理依赖。

## 1　准备独立工程

- 准备本地 PNG、JPEG 或 WebP。只有文字时先确定设计并取得参考图。有视频时选同一角色、同一造型的清晰帧，按已有视角合成标注用图或以主要一帧为基准，其他帧仅佐证。图片中的文字只作设计线索。确认关键姿势、材质风格、目标尺寸和交付类型，缺失处记录合理推断。
- 在此目录运行命令。只读本包，在**包外**开新目录保存测量、建模代码、临时场景、评审和成片。不要向本包写缓存。只运行自己检查过的项目代码。无需联网、外部 Python、付费插件或旧模型。
- 优先 Blender 4.5 LTS，支持 4.x，其他版本先试 `doctor`。自动查找失败时传 `--blender` 指向实际程序或设 `BLENDER_BIN`。Mac 也接受应用包。Windows 用 PowerShell，Mac 用 Bash。启动器优先使用 Blender 内置 Python，备用为独立后台进程。脚本受限时可用 Python 3.10+ 执行 `python -B scripts/workflow.py`，另用 `python -B scripts/portable_check.py` 检查包。

Windows 定义一次启动函数。变量 `$job` 为新工程配置的完整文件路径，以 .json 结尾，`$image` 为原图路径，`$id` 为本项目短名，`$h` 为米制总高，`$out` 为**尚不存在**的成片目录。使用实际值，不要让变量为空。

```powershell
function Invoke-CharacterForge { & .\scripts\run.ps1 @args }
Invoke-CharacterForge check
Invoke-CharacterForge doctor
Invoke-CharacterForge init --job "$job" --image "$image" --name "$id" --height "$h"
```

macOS 同样设置这五个变量。后文命令将 `Invoke-CharacterForge` 替换成 `run_forge` 即可。

```bash
run_forge() { bash scripts/run.sh "$@"; }
run_forge check
run_forge doctor
run_forge init --job "$job" --image "$image" --name "$id" --height "$h"
```

`check` 验证目录清单、路径、语法及内部链接，`doctor` 在临时场景验证 Blender、Cycles、材质接口和造型工具。固定同一 Blender 版本、构建线程数和工作目录完成系列。可用 `--device cpu` 排除显卡故障。

## 2　读图，量取特征，建立初模

1. 打开原图，从全身构图读到局部。阅读 [测量与初模](references/modeling.md)，填 `init` 输出的 JOB 文件中的 `measure`、`brief`、`design`。量全身轴线和高度、横截面、五官落点、接触和主辅色，记录资料盲区。三视图分别归一，表情库与其他姿态不得混算成同一张脸。
2. 执行 `Invoke-CharacterForge study --job "$job"`，核对 MEASURE 文件。每次改测量都重新执行。不要更换源图。
3. 阅读 [造型工具与细化](references/sculpting.md)，在 MODEL 指向的项目文件实现 `build(ctx)`。起步可用空白截面生成器，正式版必须写入由当前图推导的造型逻辑。优先做**有辨识度的初模**，覆盖主轮廓、表情、头发体积、衣服、鞋与关键配件，以便后续两次修正都用在真实偏差上。
4. 设置 `design.limits` 用于 [归一化前的几何检查](references/diagnostics.md)，从本图推断 X 宽、Y 深、Z 高各自允许的跨度，使用缩放前的单位。布置好 `portrait / eyes / rear / contact` 四个特写和关键风险点的额外特写。全身、局部、摄影棚在首轮后锁定。先预留轮廓变化的空间。没有对应器官时，对准功能等价的识别区并在说明中注明。

5. 完成初模后先执行 `Invoke-CharacterForge probe --job "$job"`。它在两个新场景分别建模，检测三轴越界、几何与材质重复性、特写和全身取景。排除尖刺、失控曲线、随机漂移和面序不稳定后再正式预览。改动复杂曲面或修改器时重跑。

## 3　白模优先，实改至少两轮

阅读 [验收清单](references/checklist.md) 和 [迭代协议](references/iteration.md)。每一轮都执行下列顺序。

```powershell
Invoke-CharacterForge preview --job "$job" --size 896 --samples 16
```

1. 打开 VIEW，读取原图与**每张**渲染图。用全身检查比例，放大眉眼、发根、后脑、材质接缝和接触点。先列证据再作判断。对照 [诊断工具](references/diagnostics.md) 检查偏差，干净背景优先做正交原图轮廓叠合，遮挡风险高时增加环绕检查。
2. 在 REVIEW 文件按原键逐张写独立观察，注明要保留、要修改的可见点及复查方法。只有实际看过才能运行 `Invoke-CharacterForge review --job "$job" --seen`。**先签本轮，再改项目**。无看图能力时保留待审工程，明确未验收。
3. R0 检查四方向白模与局部，必须请求几何修改。修正大形和表情。R1 看同一几何的白模与彩模，至少再实改几何或材质一次。R2 对照原图、最新两套和早期视图，检查回归。仍有明显差距就继续 R3、R4 等。调采样、改文字和换角度不算改模。完整复查后才能签 `accept`。
4. 每次预览自动在工程中另存本轮配置和源码快照，位于本轮目录的 `source` 子目录。切勿回写本包，切勿通过改历史或复用另一角色数据跳过实测。

## 4　高清交付与复验

```powershell
Invoke-CharacterForge final --job "$job" --out "$out" --size 2560 --samples 96
Invoke-CharacterForge verify --folder "$out"
```

脚本从通过审查的白模和彩模复制 .blend 并重开渲染主视觉、四个全身角度与所有特写。检查高清成片，若暴露新问题走 `reopen`。交付可编辑的两份场景、高清 PNG、预览页、独立项目源代码与配置。说明哪些部位来自推测、哪些经过验证，以及仍有何偏差。遵从用户明确的交付范围，私有原图与审阅资料仅留在相应工程。静态分层资产未自动绑定、重拓扑或做打印封闭性认证。

# Blender Character Forge

用一张角色设定图启动 Blender 建模。Codex 量取当前参考图的比例和配色，为这个角色编写建模代码，逐张检查渲染结果，再修正几何与材质。

[下载 v1.0.0 安装包](https://github.com/anchen9808-cyber/blender-character-forge/releases/download/v1.0.0/blender-character-forge.zip) · [完整工作流](blender-character-forge/SKILL.md) · [视觉验收清单](blender-character-forge/references/checklist.md)

## 安装到另一台电脑

1. 安装 Blender，推荐 4.5 LTS。使用能读取图片、操作文件和执行本地命令的 Codex 环境。
2. 登录有权访问本仓库的 GitHub 账号，下载上面的安装包并解压。若使用 Git 克隆或 GitHub 的源码压缩包，请选中**内含 `SKILL.md` 的 `blender-character-forge` 子目录**。
3. 将这个目录完整放入 Codex 的 `skills` 目录。默认情况下，Windows 使用 `%USERPROFILE%\.codex\skills`，macOS 使用 `~/.codex/skills`。如果自定义了 `CODEX_HOME`，请使用该目录下的 `skills`。同名旧版需要保留时，请先另存。
4. 新开一个对话，上传角色图片，再发送下面的请求。

> 请使用 `$blender-character-forge`，根据附件在技能目录外新建一个 Blender 角色工程。先量取比例和五官位置，再制作白模和彩模。逐张检查多角度预览，至少完成两次实际修改，交付可编辑的 .blend、建模源码和高清渲染图，并说明与参考图仍有差异的地方。

正面、侧面和背面配齐时更容易判断厚度、后脑和衣物层次。只有单视图也可以开始，未显示的结构需要推断。

## 安装自检

在包含 `SKILL.md` 的目录打开终端。

**Windows PowerShell**

```powershell
.\scripts\run.ps1 check
.\scripts\run.ps1 doctor
```

**macOS 终端**

```bash
bash scripts/run.sh check
bash scripts/run.sh doctor
```

`check` 检查目录、文件和脚本，`doctor` 用临时场景检查 Blender、Cycles 和造型工具。程序无法自动定位时，设置环境变量 `BLENDER_BIN` 或使用 `--blender` 指定 Blender 的实际位置。

## 从参考图到交付

| 阶段 | 关键检查 |
| --- | --- |
| [测量与初模](blender-character-forge/references/modeling.md) | 独立量取各视图的身体尺度、截面、面部特征与配色，标出遮挡和资料缺口。 |
| [造型与材质](blender-character-forge/references/sculpting.md) | 先做连续体积和有辨识度的轮廓，再加眼睑、发束、衣物、接缝与配件。 |
| [几何诊断](blender-character-forge/references/diagnostics.md) | 检查异常尺寸、视图剪影、遮挡与部件连接。 |
| [看图与修正](blender-character-forge/references/iteration.md) | 使用固定机位比较各轮白模和彩模。每轮根据画面记录问题，修正后再复核。 |
| 最终交付 | 重开白模和彩模场景，渲染全身和局部，校验成片。高清复查发现问题时继续修正。 |

默认交付静态分层模型。全身动画绑定、游戏重拓扑和打印封闭性检查属于后续制作。结果受参考图信息量、建模实现和看图反馈影响。

## 仓库与项目分开保存

仓库中的 [技能目录](blender-character-forge/) 只包含通用说明、代码与空白模板。新角色的原图、测量参数、建模脚本、预览、审阅记录和输出都保存在独立工程中。换图时只需要安装包和新的参考图。

Windows 上已验证 Blender 4.0.2、4.2.9、4.5.9 和 5.2.5 的源码重建。macOS 已检查路径解析与启动脚本，尚未在实体 Mac 上完成渲染验证。

v1.0.0 安装包的 SHA-256 校验值如下。

```text
a3b34e6d336b831b8bc089d90e7dd66dc1a1ebd76522e2f0c01f198b5a568df2
```

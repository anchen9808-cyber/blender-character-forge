# Blender Character Forge

**给 Codex 一张角色图，让它用 Blender 做出能打开、能旋转、能继续编辑的 3D 白模和彩模。**

## [⬇ 直接下载 Skill · Windows 和 Mac 通用（约 140 KB）](https://github.com/anchen9808-cyber/blender-character-forge/releases/latest/download/blender-character-forge.zip)

下载无需登录 GitHub。已经用过 Codex 的人可以直接复制下面的安装口令。整个过程不需要自己写代码或打开终端。

> **先准备两个工具**　电脑上需要有 [Codex](https://openai.com/codex/) 和 [Blender](https://www.blender.org/download/lts/4-5/)，推荐 Blender 4.5 LTS。请使用能访问本地文件、运行 Blender 和查看图片的 Codex 环境。这个 ZIP 是给 Codex 使用的技能，**不要在 Blender 的插件设置中安装**。

## 1　安装一次

### 已经下载了 ZIP

双击打开压缩包，把里面的 **blender-character-forge** 文件夹解压出来。在 Codex 里打开解压后的文件夹。点击下面文本框右上角的复制按钮，粘贴到 Codex 对话里发送。

```text
请检查当前文件夹中的 blender-character-forge 技能，找到包含 SKILL.md 的目录，安装到我的个人 Codex 技能目录。保留其他技能。如果已有同名版本，请先备份到技能目录外。安装后运行 check 和 doctor，确认你能找到 Blender，并用中文告诉我是否可以开始建模。
```

### 或者直接让 Codex 从 GitHub 安装

如果还没下载，可以跳过手动解压，直接把下面整段发给 Codex。两种方式选一种即可。

```text
请用 $skill-installer 从 https://github.com/anchen9808-cyber/blender-character-forge/tree/main/blender-character-forge 安装这个技能。保留我已有的技能。安装后运行它的 check 和 doctor，确认能调用本机 Blender，并用中文告诉我结果。
```

## 2　发一张图，开始建模

在 Codex 新开一个对话，选一个存放建模作品的文件夹。上传角色图片，再复制下面这段。

```text
请用 $blender-character-forge 根据这张图创建一个新的 Blender 角色工程。先看图量取比例，再做白模和彩模。请逐张查看正面、侧面、背面和局部预览，至少实际修改两轮。最后给我能用 Blender 打开的 .blend 文件、高清渲染图和建模源码，并告诉我哪里还和原图有差异。
```

**怎么选图更容易做好？** 尽量给一张背景干净、头发到鞋子都拍全的图片。如果有同一角色的正面、侧面和背面，请一起提供。只给正面也能开始，背面和被遮挡的结构会由 Codex 推测。

## 3　看结果，继续修改

- **想快速看效果**　打开交付的高清图片或本地预览页。
- **想转一圈看细节**　用 Blender 打开白模或彩模的 `.blend` 文件。
- **想改造型**　回到原来的 Codex 对话，直接描述想改的地方。比如可以发下面这句。

```text
请保留现在的脸型、表情和衣服，只调整后脑的发束，让它更蓬松。保留上一版，使用相同角度重新渲染白模和彩模，给我看修改前后的对比。
```

## 常见问题

**下载后看到好几个文件夹，该选哪一个？**

找到打开后能直接看到 `SKILL.md`、`scripts` 和 `references` 的文件夹。下载错了也可以回到页面顶部点击“直接下载 Skill”。

**安装完找不到技能？**

先新开一个 Codex 对话。仍然找不到时，重启 Codex，再请它检查安装位置。也可以查看 [Codex 技能说明](https://developers.openai.com/codex/skills/)。

**提示找不到 Blender？**

确认 Blender 能单独打开，把安装位置告诉 Codex，请它重新运行环境检查。允许本地运行后才能生成真正的三维文件。

**能直接做游戏角色动画吗？**

默认交付的是分部件的静态角色。要做动作，还需要骨骼绑定和动画制作。每张参考图都需要独立建模和看图修正，效果与耗时因图和电脑配置而异。

<details>
<summary>工作流、兼容性和安装包校验</summary>

- [完整流程](blender-character-forge/SKILL.md) · [测量与初模](blender-character-forge/references/modeling.md) · [造型与材质](blender-character-forge/references/sculpting.md)
- [视觉验收清单](blender-character-forge/references/checklist.md) · [几何诊断](blender-character-forge/references/diagnostics.md) · [迭代协议](blender-character-forge/references/iteration.md)
- [技能目录](blender-character-forge/) 只包含通用工具、说明与空白模板。请把角色原图、测量、建模代码和渲染记录保存在项目目录。
- 已在 Windows 上用 Blender 4.0.2、4.2.9、4.5.9、5.2.5 重建同一份角色源码。macOS 已检查程序路径与启动脚本，尚未做实体 Mac 渲染测试。
- [v1.0.0 安装包](https://github.com/anchen9808-cyber/blender-character-forge/releases/download/v1.0.0/blender-character-forge.zip) 的 SHA-256 为 `a3b34e6d336b831b8bc089d90e7dd66dc1a1ebd76522e2f0c01f198b5a568df2`。

</details>

# Blender 角色工坊 · 2.2 RC3

[**下载 Skill · 645 KB**](https://github.com/anchen9808-cyber/blender-character-forge/releases/download/v2.2.0-rc.3/blender-character-forge-2.2-RC3.zip)　｜　[下载小雪跟练包 · 内含同一份 Skill](https://github.com/anchen9808-cyber/blender-character-forge/releases/download/v2.2.0-rc.3/blender-character-forge-2.2-RC3-Xiaoxue.zip)

电脑装好 Blender，打开能读文件、能调用本机 Blender 的 AI，例如 Codex。把 **Skill 压缩包和角色图** 一起发过去，复制这句话就能开始。

> 请解压并阅读附件里的 `blender-character-forge/SKILL.md`，按「强还原」流程调用本机 Blender，根据我上传的角色图制作可编辑的 3D 模型。先给我白模和原图对照，等我确认后再上色。

已经装好这个 Skill，附图说 **强还原** 就行。没有识别到时，发 `$blender-character-forge 强还原`。

[从画第一张图到交付模型](docs/GUIDE.zh-CN.md)　｜　[查看预发布页](https://github.com/anchen9808-cyber/blender-character-forge/releases/tag/v2.2.0-rc.3)

<a href="docs/GUIDE.zh-CN.md"><img src="docs/xiaoxue.png" width="360" alt="小雪角色建模教程封面"></a>

[看 20 秒演示](https://github.com/anchen9808-cyber/blender-character-forge/releases/download/v2.2.0-rc.3/Xiaoxue-Forge-Demo.mp4)　｜　[九页图文手册 PDF](https://github.com/anchen9808-cyber/blender-character-forge/releases/download/v2.2.0-rc.3/Xiaoxue-Guide-zh-CN.pdf)　｜　[九张竖版教程图](https://github.com/anchen9808-cyber/blender-character-forge/releases/download/v2.2.0-rc.3/Xiaoxue-Guide-9-images.zip)

小雪是原工程精修案例。跟练包内含设定图、离线互动教程、手册和提示词。展示素材仅使用小雪，下载包不含模型源文件或校准图库。

## 看完白模怎么说

先看脸型和眼神，再看正面、侧面、背面的轮廓。只想改一处时，可以这样说。

> 保留脸型，把画面左边的眼睛再眯一点，视线别变。先给我看同角度白模近景。

满意后，发下面这句。

> 白模确认，可以上色。保持脸型、眼神、姿势和机位，交付可编辑的 `.blend` 文件和高清三视图。

## 2.2 RC3 更新

- **按原图建模**　每个新角色独立起稿。多视图先确定主姿，再用其他角度补足侧面和背面的结构。
- **逐眼核对**　同一主姿双眼清晰时，分别核对两眼的轮廓、开合和视线，保留原画里的不对称表情。
- **先看白模**　同角度对照原图，确认脸型、神态和轮廓后再上色。
- **检查会话设置**　强还原推荐 GPT-6.3（含 Astra）+ ultra。设置不同或无法核实时会提示一次，沿用当前设置继续。

[使用说明](blender-character-forge/SKILL.md)　·　[强还原流程](blender-character-forge/references/strong.md)　·　[测试与打包](tests/README.md)

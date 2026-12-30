# 从一张角色图到可编辑的 Blender 模型

[**下载 RC3 Skill · 含案例入口**](https://github.com/anchen9808-cyber/blender-character-forge/releases/download/v2.2.0-rc.3/blender-character-forge-2.2-RC3-Cases.zip)　｜　[**下载小雪完整包 · 含 Skill、教程和两个模型**](https://github.com/anchen9808-cyber/blender-character-forge/releases/download/v2.2.0-rc.3/Xiaoxue-Complete-RC3.zip)

电脑装好 Blender，打开能读文件、能调用本机 Blender 的 AI，例如 Codex。把 **Skill 压缩包和角色图** 一起发过去，复制这句话就能开始。

> 请解压并阅读附件里的 `blender-character-forge/SKILL.md`，按「强还原」流程调用本机 Blender，根据我上传的角色图制作可编辑的 3D 模型。先给我白模和原图对照，等我确认后再上色。

已经装好这个 Skill，附图说 **强还原** 就行。没有识别到时，发 `$blender-character-forge 强还原`。

如果对话读不了 ZIP，先解压，再让本机 AI 打开解压后的文件夹，阅读里面的 `SKILL.md`。

## 还没有角色图

把下面的描述发给能画图的 AI。可以替换成自己的角色设定。

> 画一个原创 3D 风格角色，浅金棕色高马尾、奶油色耳罩、雾蓝短外套、米白工装裤和深蓝雪靴。微微歪头，单侧挑眉，嘴角轻扬。一个人，正面全身，平视，浅色背景，发顶和鞋底完整。

选好主图就可以开始。想让背面、发型和衣服更准确，可以再补一张三视图。

> 以我刚选定的角色图为准，画同一角色的正面、侧面、背面三视图。保持发型、脸型、表情和服装一致，等高、脚底对齐。

把主图、三视图和 Skill 一起发给建模的 AI，使用页首指令。多张图有差异时，说明以哪张为准。

## 小雪 · 独立案例

[白模 .blend · 63.4 MiB](https://github.com/anchen9808-cyber/blender-character-forge/releases/download/v2.2.0-rc.3/Xiaoxue-Clay.blend)　｜　[彩模 .blend · 63.6 MiB](https://github.com/anchen9808-cyber/blender-character-forge/releases/download/v2.2.0-rc.3/Xiaoxue-Color.blend)　｜　[白模和彩模对照](cases/xiaoxue/README.md)

已安装本页 RC3 案例版，直接说 **打开小雪案例**。也可以只打开白模或彩模。完整包解压后，在 `05-小雪工程` 里就能找到两份可编辑的静态工程。

> 打开小雪案例，对比白模和彩模。用同一机位给我看正面和脸部近景，讲讲眉眼和绒衣的做法。

每次换新角色，按自己的图建模。安装和普通「强还原」都不会自动加载小雪。

## 从设定图独立练习

解压完整包，打开 `01-打开教程.html` 可以离线查看白模和成品。把其中的 Skill 压缩包和 `04-小雪角色设定.png` 发给 AI，在页首指令后补一句。

> 以左上三视图里最左边的站姿为准，侧面和背面只补充结构。保留主图的歪头角度、眉眼和嘴角。

<img src="xiaoxue.png" width="360" alt="小雪角色建模教程封面">

[看 20 秒演示](https://github.com/anchen9808-cyber/blender-character-forge/releases/download/v2.2.0-rc.3/Xiaoxue-Forge-Demo.mp4)　｜　[九页图文手册 PDF](https://github.com/anchen9808-cyber/blender-character-forge/releases/download/v2.2.0-rc.3/Xiaoxue-Guide-zh-CN.pdf)　｜　[九张竖版教程图](https://github.com/anchen9808-cyber/blender-character-forge/releases/download/v2.2.0-rc.3/Xiaoxue-Guide-9-images.zip)

[旧版轻量跟练包 · 仅教程和原版 Skill](https://github.com/anchen9808-cyber/blender-character-forge/releases/download/v2.2.0-rc.3/blender-character-forge-2.2-RC3-Xiaoxue.zip)　·　[原版 RC3](https://github.com/anchen9808-cyber/blender-character-forge/releases/download/v2.2.0-rc.3/blender-character-forge-2.2-RC3.zip)　·　[案例版文件校验值](https://github.com/anchen9808-cyber/blender-character-forge/releases/download/v2.2.0-rc.3/Xiaoxue-RC3-SHA256SUMS.txt)

## 看完白模怎么说

先看脸型和眼神，再看正面、侧面、背面的轮廓。只想改一处时，可以这样说。

> 保留脸型，把画面左边的眼睛再眯一点，视线别变。先给我看同角度白模近景。

满意后，发下面这句。

> 白模确认，可以上色。保持脸型、眼神、姿势和机位，交付可编辑的 `.blend` 文件和高清三视图。

需要更多分步指令时，打开完整包里的 `03-全流程提示词.txt`，挑当前步骤复制即可。可选的 Forma 展台工具另见 [Blender Forma](https://github.com/anchen9808-cyber/blender-forma/tree/74cc072ee0e71274686eafa8b8485750f3559948/blender-forma)。

## 2.2 RC3 更新

- **按原图建模**　每个新角色独立起稿。多视图先确定主姿，再用其他角度补足侧面和背面的结构。
- **逐眼核对**　同一主姿双眼清晰时，分别核对两眼的轮廓、开合和视线，保留原画里的不对称表情。
- **先看白模**　同角度对照原图，确认脸型、神态和轮廓后再上色。
- **检查会话设置**　强还原推荐 GPT-6.3（含 Astra）+ ultra。设置不同或无法核实时会提示一次，沿用当前设置继续。

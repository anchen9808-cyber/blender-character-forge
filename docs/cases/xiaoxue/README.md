# 小雪 · 从白模到彩模

[白模 .blend · 63.4 MiB](https://github.com/anchen9808-cyber/blender-character-forge/releases/download/v2.2.0-rc.3/Xiaoxue-Clay.blend)　｜　[彩模 .blend · 63.6 MiB](https://github.com/anchen9808-cyber/blender-character-forge/releases/download/v2.2.0-rc.3/Xiaoxue-Color.blend)

[**下载 RC3 Skill · 含案例入口**](https://github.com/anchen9808-cyber/blender-character-forge/releases/download/v2.2.0-rc.3/blender-character-forge-2.2-RC3-Cases.zip)　｜　[**下载小雪完整包 · 含 Skill、教程和两个模型**](https://github.com/anchen9808-cyber/blender-character-forge/releases/download/v2.2.0-rc.3/Xiaoxue-Complete-RC3.zip)

| 白模 · 看形体 | 彩模 · 看材质和灯光 |
|:---:|:---:|
| ![小雪白模正面](clay-front.jpg) | ![小雪彩模正面](color-front.jpg) |
| ![小雪白模面部近景](clay-portrait.jpg) | ![小雪彩模面部近景](color-portrait.jpg) |

这四张图由上面的两个 Blender 工程直接渲染。先看左右眼睑的倾斜、眉峰的高低和嘴角的弧线，再看上色后的眼白、鼻尖和绒衣纤维。两版的 345 个网格和曲线对象逐一核对过，几何与位置一致。材质、灯光和色彩管理有差别。

## 打开案例

解压完整包后，直接用 Blender 打开 `05-小雪工程` 里的文件。想让本机 AI 带你看，打开解压后的目录，发下面这句。

> 请解压并阅读这个目录里 Skill 压缩包的 `blender-character-forge/SKILL.md`，打开小雪案例，用同一机位对比白模和彩模的正面和脸部。

已经装好本页的 RC3 案例版，直接说 **打开小雪案例**。想只看一个文件，可以说「只打开小雪案例的白模」。Skill 优先使用本地工程，缺少时按需从本页的发布附件获取。

## 自己做一遍

把 `04-小雪角色设定.png` 和 Skill 压缩包交给能调用本机 Blender 的 AI。

> 请先读压缩包里的 SKILL.md。强还原，以左上三视图最左侧的站姿为准，从设定图独立建模。保留歪头角度、两边眉眼的差异和微微上扬的嘴角。先看白模与原图的对照，等我确认再上色。

练习完成后再打开成品对照。换成自己的角色时，把你的参考图发给 AI，照常说「强还原」。

## 在 Blender 里查看

| 想看什么 | 在大纲视图里找 |
|---|---|
| 只把角色追加到新场景 | `Character · Snow` 集合 |
| 灯光、背景与相机 | `Studio · Cycles` 集合 |
| 正面、侧面、背面 | `View · front`、`View · side`、`View · back` |
| 脸部和眼神 | `View · portrait`、`View · eyes` |

选中相机后，按 `Ctrl + 小键盘 0` 设为活动相机，再按 `F12` 渲染。想改造时先另存副本。

两个文件均为可编辑的静态站姿工程，已用 Blender 5.2.5 LTS 验证。无外部贴图依赖，不含骨骼绑定和动画。

[回到 RC3 用法](../../GUIDE.zh-CN.md)　·　[20 秒演示](https://github.com/anchen9808-cyber/blender-character-forge/releases/download/v2.2.0-rc.3/Xiaoxue-Forge-Demo.mp4)　·　[文件校验值](https://github.com/anchen9808-cyber/blender-character-forge/releases/download/v2.2.0-rc.3/Xiaoxue-RC3-SHA256SUMS.txt)

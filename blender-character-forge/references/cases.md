# 可选案例工程

本目录只用于用户点名的案例。安装、环境检查、普通建模、附图强还原都不自动联网、加载或套用案例。工程独立存放在 Skill 目录外。用户的其他角色仅以本次参考图和已确认的资料为造型依据。

## 小雪 · 白模和彩模

[案例说明与同机位对照](https://github.com/anchen9808-cyber/blender-character-forge/blob/release/2.2.0-rc.3/docs/cases/xiaoxue/README.md)。这些是可编辑的 Blender 静态工程，使用 Blender 5.2.5 LTS 验证。每个工程都带有独立的角色、相机与灯光。

|文件|字节数|SHA-256|
|---|---:|---|
|[Xiaoxue-Clay.blend](https://github.com/anchen9808-cyber/blender-character-forge/releases/download/v2.2.0-rc.3/Xiaoxue-Clay.blend)|66466435|`4d7310d42f1b1c8a3fe42b241f86c8b624d83745e1e255624d95dd202528e2cd`|
|[Xiaoxue-Color.blend](https://github.com/anchen9808-cyber/blender-character-forge/releases/download/v2.2.0-rc.3/Xiaoxue-Color.blend)|66658240|`abadd3bed25429079037ab2fe63c0008a7914cf738bb313ab6c74defe68f397d`|

### 按用户请求取用

- “打开小雪案例”或“对比小雪案例的白模和彩模”取两份。只点名其中一个版本时只取对应工程。用户仅询问用法或链接时，直接给说明或链接。
- 优先在用户指定目录、当前工作区或解压包的 `05-小雪工程` 内查找。确实需要取得官方工程且本地没有时，按上表的 GitHub 地址下载至独立项目目录。下载用临时文件，校验文件长度和 SHA-256 后再使用。不要覆盖已有文件或将案例存入 Skill。无法下载时提供对应直链。
- 本地同名文件校验值不一致，保留它，视作可能被编辑的副本。要核对原作时使用独立的新文件。用户明确指定自己的改版时按改版处理并标明来源。
- 用独立 Blender 进程打开，关闭自动执行脚本，保留当前工作和原工程。对照时按同一机位输出两版的正面和脸部近景。相机为 `View · front` 和 `View · portrait`，细看眼睛用 `View · eyes`。区分造型、材质与灯光造成的变化。只报告实际看到或测得的结果。
- 用户要在原作上改色或改造时先另存副本。仅需角色时追加 `Character · Snow` 集合，`Studio · Cycles` 存放布景与灯光。
- 用户要求按设定图从零跟练时，新建独立工程，只用指定原图，按强还原流程先交白模。用户要求对照成品后才打开案例。不要把现成工程当作新建成果。

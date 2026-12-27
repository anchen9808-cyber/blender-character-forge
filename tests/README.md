# 开发和复测

用户安装只需要 `blender-character-forge` 目录。这里是开发工具。所有输出请写到源码和安装目录之外的空路径。使用 Python 3.10+。有 NumPy 时会额外测试有向面和顶点存储，Blender 自带的 Python 可以执行。

```bash
python -I -B -X utf8 tests/test_release.py
python -I -B -X utf8 tests/package.py --out "../forge-release"
```

`package.py` 的打包清单固定，检查源码后创建用户包与源码包并按字节回查。若新增文件，需要同步 `scripts/portable_check.py` 和打包清单。PNG、临时工程、原始参考、机器路径及账号配置不属于发布内容。`assets/quality` 的 WebP 是程序造型校准样张。

## Blender 验证

设置 `BLENDER_BIN` 指向程序，或者传 `--blender`。一次跑一套，有较大临时磁盘和内存开销。`family` 执行八种默认搭配和两种材质，保存、重开、核对八个机位。`matrix` 执行 64 种组合的彩模建模、存档和重开，不做图像相似度判断。

```bash
python -I -B -X utf8 tests/render_matrix.py --mode family --out "../family" --size 960 --samples 12
python -I -B -X utf8 tests/render_matrix.py --mode matrix --out "../matrix"
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P tests/render_details.py -- "../family" "../closeups" auto
```

`--resume` 只重读已有成功记录。先核对原构建版本及参数，受损或中断的目录应保留并在新路径重测。`render_details.py` 在八个默认场景中重新渲染局部，生成每人一张肖像和一张风险区域特写。另用 `show --calibration --steps 16 --size 960 --samples 12` 保存正面透明帧。不要替换为实际客户项目的图片。

## 行为验收

- 未标记测量点时不允许把部件模板充当成片。对一张新的参考图实际走完 `init → study → atelier → probe → preview → review`。至少两次实改后交付白模，核对目录里没有彩色主场景。
- 仅在已签白模上执行 `paint`，核对两种外观的顶点位置、同机位投影和复开后的材质，再执行 `final / verify`。额外检查改动输入、调包或遗漏图像时程序会拒绝错误交付。
- 在另一条含中文、空格的路径中 `bundle / rebuild`。同一构建测试 `--strict`，不同版本逐顶点比对。检查真实颜色、背景、发梢、唇角和衣鞋触点。单元测试不替代艺术验收。
- 离线打开 `show` 输出。窄屏、横屏和桌面分别测试全体、双人、单人、换人、转角、重置、半身和三种外观。可选实时桥接基于 Blender Forma 的 `74cc072e` 版接口。其余版本若签名不匹配，可显式使用 `--forma-original` 或直接使用内置转台。

## 适用性记录

本版的 Windows 验证覆盖 Blender 5.2.5 LTS、4.5.18 LTS、OptiX 和 CPU。侧重验证 5.2.5 的八组造型和 4.5.18 的跨版本复建。macOS 应用包与 Linux 可执行文件查找使用模拟目录。Bash 参数通过兼容终端测试，尚未在这两类系统完成原生渲染。最高推理档位通过本机 Codex 模型目录和启动参数验证，未以测试为由发起另一个付费推理会话。

## 2.1 的复测重点

确认 `match` 使用原画实测坐标与 Blender 保存的相机，检查发夹、瞳心和嘴线。再用 `studio` 从通过评审的项目和配方复建副本分别导出。断网检查正面、侧面、背面、局部、旋转、材质切换和模型下载。查看网页光照和 Cycles 的差异，检查局部织带与发丝。合并重复面后需要重新导入 GLB 核对几何。

发布中的双技能包按目录附带[配套 Forma](https://github.com/anchen9808-cyber/blender-forma/tree/74cc072ee0e71274686eafa8b8485750f3559948/blender-forma)。`tests/package.py` 只打包本仓库的建模技能和源码。配套工具以 `SHA256SUMS` 为准。单独获取的 ZIP 与重新打包的 ZIP 可因压缩设置和时间戳而有不同的文件摘要，比较时请逐个解压核对文件内容。

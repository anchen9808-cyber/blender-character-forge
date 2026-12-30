# 单人精细展台

用于已完成评审的 atelier 彩模。展台从三维场景的可见物体重取网格，分层保留单丝、发束、衣片、细带与扣件，计算头发流向和织纹，在 Blender 烘焙光照和接触阴影，输出可离线旋转的 Forma 页面。白模和淡彩切换使用同一份展示网格。原始白模、彩模与 Cycles 成片仍然分开交付。

## 输入和环境

- 优先使用造型时的桌面 Blender 版本。需 Cycles、随 Blender 提供的 Python 和 NumPy。浏览器需支持 WebGL 2。可以用 CPU。大模型运行时应有足够内存和临时磁盘空间，每次只做一个角色。生成页面需要 Blender，打开已生成的单页无需安装它。
- 使用[配套 Forma](https://github.com/anchen9808-cyber/blender-forma/tree/74cc072ee0e71274686eafa8b8485750f3559948/blender-forma)。把未更改的 `blender-forma` 与 `blender-character-forge` 放在同一父目录，工具按配套清单核验。也可以用 `--forma "$forma"` 显式指向已经检查过的可信目录。脚本会执行指定目录里的本地工具。如果查看器接口有变化，使用配套版本，不篡改用户已有安装。
- 此命令依赖 atelier 的角色资产集合、眼部定位、脸部参数、头发颜色和材质属性。自定义项目、只有白模、多角色并排用[常规展台](../../../references/portability.md)。自定义材质应逐一核对导出前后的效果。
- 只读取通过评审的最新版或成功的复建副本。若导出时又改了发丝、脸型、衣片等，先回到工程修正并重新检查。每次输出到空的新路径。

## 操作

使用 [主入口](../../../SKILL.md) 中的函数。两种输入二选一。

```powershell
Invoke-CharacterForge studio --job "$job" --label "$name" --sheet "$sheet" --out "$html" --glb "$mesh"
Invoke-CharacterForge studio --source "$rebuilt" --label "$name" --out "$html"
```

`--source` 指向含有 proof.json、comparison.json 和新模型的复建结果。不要把只含代码的配方直接传入。若要重新建模，先看[运行与迁移](../../../references/portability.md)。

- `--sheet` 嵌入设定图，`--note` 填一句公开可见的角色说明，`--glb` 另存展示网格。未指定时只写单页。
- 可用 `--anchors "$map"` 读取[原图核对](../../../references/identity-proof.md)的测点表。展台用 mouth、pin 对应的三维物件中心作为取景目标。无发饰时省略 pin。有遮挡、多个发饰或特写偏移时，先检查对象本身和头部角度。
- 默认烘焙 64 采样，网格密度参数 1.98。可用 `--samples 32 --quality 1.4` 快速复查，或在资源允许时提高到 2.3。密度会同时改变展示网格和头发保留率。单独 GLB 在其他查看器中的材质与 Forma 可能不同。
- 输出资料含可下载的网格和选填图片。输出前确认分享范围。所有处理在本地执行。

## 实看

断网打开交付文件，拖动并查看正面、斜侧、背面和局部。切灰白、淡彩、彩色，比较同一眼神和相同角度的发际。放大检查领子两道织带、袖口转弯、帽缘缝线、领口拉链、嘴角、眼皮和鞋带。若装饰下的面片穿出，先保留装饰及其贴合面两层的细分，再调简化参数。静态封面只能作为不支持 WebGL 时的提示。浏览器没有实际显示三维网格时，不能报告实时验收通过。


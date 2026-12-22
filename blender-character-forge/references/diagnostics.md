# 诊断工具

所有诊断都操作已保存的静态场景，只在新位置写报告。使用已选 Blender 程序运行，传入实际文件路径。除明确写为 JSON 或 HTML 的输出外，`--out` 选尚不存在的目录。报告可能含当前参考图、参数和局部投影，只留在项目目录。`--help` 可查每个脚本选项。Windows 直接按下式运行，Mac 用下一行。`$tool` 是表中脚本名，不含后缀，`$bin` 是可执行文件的实际路径，Mac 在应用包的 Contents、MacOS 下。

```powershell
& "$bin" -b --factory-startup --disable-autoexec --python-exit-code 1 -P "scripts/$tool.py" -- --help
```

```bash
"$bin" -b --factory-startup --disable-autoexec --python-exit-code 1 -P "scripts/$tool.py" -- --help
```

将最后一个 `--help` 换成对应参数。每次用新的输出位置，原成片目录保持只读。

## 在归一化前找异常几何

在 JOB 的 `design.limits` 写入 `[[最小宽,最大宽],[最小深,最大深],[最小高,最大高]]`。每项为有限的非负数，最大值应大于最小值。从原图宽高、侧面深度和预留的造型变化推算，单位与生成器归一化前一致。若缺少侧面，给深度留足范围，记下推断。无可靠界限时可省略该字段，同时在数值报告和预览图中核对三轴跨度。

使用 `Sculpt.finalize` 时，会在缩放前自动对提供的范围执行 `form_utils.check_envelope`，采集修改器求值后的边界、极值件和最长边。运行主启动器 `probe --job "$job"` 会在两个独立新场景内分两次构建，检查所有求值顶点、面连接、顺序、外观、特写、摄影棚取景和尺度。使用和预览相同的 `--threads`，默认 9。不写渲染、不确认评审，也不改变相机锁定或记录。数值合格仍要看图。后续轮次如已有锁定机位，真正的预览仍以锁定值为准。

两次几何报错时先检查列出的对象。观察随机数是否局部设种、集合迭代是否排序、同名截断和生成顺序是否一致。对重复小件使用 `s.ellipsoid` 的确定性经纬环和极点。动态拓扑、重网格、随机散点和部分修改器可能给出相同坐标和不同面序。先核实几何与面序哪一个不同，固定生成顺序或冻结可信网格，再重跑预检。保留严格的一致性检查。

一根失控的长边就能把主体压成全身画面中的小点。先看异常轴的边界贡献件、各部位长边端点和局部截面，用 `inspect_asset` 报告复核。逐个隔离实体化、倒角和细分。曲面行间折返、近零间距、法向接近反转时，均匀实体化可能把端点推出很远。修正参数化方向和曲面连续性，必要时关闭该局部的均匀厚度或手工生成内外层。不要裁掉异常顶点、改相机缩放或用错误的总高锁定取景。若第一轮已失真，保留记录，用修正后有效几何重新锁定摄影视角。

## 测原图偏差

1. `silhouette` 传 `--job "$job" --input "$clay" --out "$dir"`。它将工程全高、主框和中轴转成匹配的水平正交相机，移除棚景的可见几何，按实际网格和曲线渲染透明投影，输出投影 PNG、像素统计和独立 HTML 遮罩对照。
2. 其他方向追加 `--box X Y W H --register TOP BOTTOM AXIS --azimuth DEGREES`，全部用**该方向**在整图中的真实像素。鼻朝右用 −90 度，朝左用 90 度，背面用 180 度。可用 `--device cpu` 或实际支持的 GPU，`--samples` 控制边缘采样。若姿态或镜头明显不同，请只作趋势判断。
3. 仅在独立角色、纯色背景或真实透明底使用。默认估计四角背景色，前景为与背景某一通道差值达到 `--threshold` 的有效像素。默认阈值 36，范围按 8 位色。`--background R G B` 可手动给背景，`--alpha` 仅用真实透明通道。白鞋、阴影、文字、浅色部件可能误分，务必看网页。目标外缘碰边、对位不稳定或阈值改变影响大时，先改测量。不要为了提高数值任意挪动参照轴或缩小模型。
4. 查看分带左右偏移、交并比、边缘中位绝对差和尾部误差。橙为仅原图，蓝为仅模型。两边同向偏先查轴向和重心，反向偏查宽度。交并比仅反映剪影，不能证明表情、相似度、发束或材质正确。
5. 要逐点量误差，用 [画布](../assets/landmarks.html) 导出标注。`check_projection` 传 `--input "$scene" --anchors "$points" --map "$map" --out "$report"`，输出新 JSON。映射包含 `view` 标注框、`camera` 已对齐相机对象名和 `features` 字典。每个标注点对应 `object` 和 `mode`。使用 `pivot`、`local` 加 `xyz`、`box`、`left / right / top / bottom`。前提是相机投影与框吻合，特写框不可对应全身相机。用 `stage_views` 生成原图对齐的额外角度，传 `--input "$scene" --image "$image" --anchors "$points" --plan "$plan" --out "$dir"`。计划包含场景单位的 `height`、地面中央 `origin` 三元组和 `views` 数组。每个视角写标注框 `box`、`top / bottom / axis_x` 像素及 `azimuth` 度数，输出只用于比较。

## 查漏底和穿插

- `inspect_asset` 传 `--input "$scene" --out "$dir"`，生成对象统计和审计 JSON。长边提示仅是筛查线索。加 `--pair "obj:$pattern" "col:$group"` 可用区分大小写的通配符重复检查两组表面相交。结果可能包含缝入、压入等有意接触，也可能遗漏完全包在内部的零件，须结合切向视图判断。
- 检查毛发覆盖时加 `--focus "$collection" --watch "$pattern" --views orbit --size 448`。focus 必须是同时包含发底和覆盖发束的集合，watch 是该集合内要观察的对象名通配符。`--views quick` 用于定位，`orbit` 覆盖 86 个方向。单独隔离某个子集合可能隐藏其他真实遮挡物。按需要用较宽父集合，或者限定区域。
- 若只查完整肤面的一部分，用 `--watch-box MINX MINY MINZ MAXX MAXY MAXZ` 选择无修改器的基础网格局部坐标面心。不要把本应可见的脸、耳、后颈或分缝算成漏底。给相同的 `--center X Y Z --span WIDTH` 锁定世界空间正交投影，避免前后轮次机位变化。`--no-fine` 只隐藏该集合内的普通 CURVE 物体，需清楚哪些部件因此消失。
- `locate_watch` 传 `--input "$scene" --audit "$audit" --view worst --out "$report"`。从 PNG 的可见像素回投到部件位置，输出新 JSON，找出要改哪一段。用主启动器 `visibility "$audit" --out "$page" --embed` 生成离线 HTML。两份同投影报告可在第一份后加第二份路径。零可见只代表所选角度、对象、阈值和像素分辨率。不能据此声明连续空间完全没有露底或断层。

## 查着色、层次和复现

|工具|输入与判读|
|---|---|
|`material_pass`|`--input "$color" --clay "$clay" --uniform --out "$dir"`，可加 `--camera "$camera" --size W H` 及若干组 `--add "$collection"`。按相同画幅、灯光与相机比较统一灰、分区白模、分组还原和彩模，查哪一层削弱体积。横纵比与原机位一致。|
|`check_controls`|`--input "$clay" --other "$color" --out "$report"`。输出新 JSON。根随动外，可加 `--pivot "$pivot" --follow "col:$moving" --stay "col:$fixed"` 复核指定枢轴旋转。用真实集合名，跟随和静止项均可重复。只检验刚性父子关系。|
|`compare_scenes`|`--baseline "$approved" --candidate "$rebuilt" --out "$report" --require-match`。比较同一材质版本的原场景与独立重建场景。检查顶点、拓扑、材质、灯光和机位，输出新 JSON。跨平台浮点和修改器顺序差异应保留说明。白模与彩模本来就有灯光、材质差异，只验证几何一致时请用上一行的 `check_controls` 和 `--other`。|

自动测试发现异常时先看定位证据，再修项目。不要把错位的遮罩、不同角度的渲染、临时材质试样或项目记录放入可复用包。

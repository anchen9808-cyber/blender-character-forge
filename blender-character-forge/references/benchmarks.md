# 校准部件索引

这 32 张图来自 `demo` 的八套校准模型。全身是 960 像素长边的 Cycles 环绕帧，局部是 880 像素的独立机位。它们由发行版的造型部件和校准参数生成，所有图都能在本地查看。这些图只用来认识底模、测安装、选部件。用户给出的正片和同系列展台是验收依据。打开当前参考和新渲染逐处比对，不能用这八套样板的相似度推断验收结论。

|起点|灰白全身|彩色全身|表情与头发|重点细节|
|---|---|---|---|---|
|`rain`|[白模](../assets/quality/rain-clay.webp)|[彩模](../assets/quality/rain-color.webp)|[发髻、碎发与眉心](../assets/quality/rain-color-portrait.webp)|[雨衣光泽、格纹和抽绳](../assets/quality/rain-color-contact.webp)|
|`skate --board`|[白模](../assets/quality/skate-clay.webp)|[彩模](../assets/quality/skate-color.webp)|[卷发穿出帽缘](../assets/quality/skate-color-portrait.webp)|[板面、轮轴和帆布鞋](../assets/quality/skate-color-boots.webp)|
|`street`|[白模](../assets/quality/street-clay.webp)|[彩模](../assets/quality/street-color.webp)|[刺发层次与压眉](../assets/quality/street-color-portrait.webp)|[斜后发底覆盖](../assets/quality/street-clay-rear.webp)|
|`sport`|[白模](../assets/quality/sport-clay.webp)|[彩模](../assets/quality/sport-color.webp)|[短发边缘与紫发夹](../assets/quality/sport-color-portrait.webp)|[拉链、条纹和罗纹](../assets/quality/sport-color-contact.webp)|
|`stereo`|[白模](../assets/quality/stereo-clay.webp)|[彩模](../assets/quality/stereo-color.webp)|[耳机压发和侧瞥](../assets/quality/stereo-color-portrait.webp)|[长发后脑流向](../assets/quality/stereo-clay-rear.webp)|
|`study`|[白模](../assets/quality/study-clay.webp)|[彩模](../assets/quality/study-color.webp)|[镜圈与眼睑](../assets/quality/study-color-portrait.webp)|[针目、绞花与包带](../assets/quality/study-color-contact.webp)|
|`alpine`|[白模](../assets/quality/alpine-clay.webp)|[彩模](../assets/quality/alpine-color.webp)|[护目镜和卷发积雪](../assets/quality/alpine-color-portrait.webp)|[帽兜、羽绒绗缝和拉头](../assets/quality/alpine-clay-contact.webp)|
|`frost`|[白模](../assets/quality/frost-clay.webp)|[彩模](../assets/quality/frost-color.webp)|[马尾、耳罩与绒毛](../assets/quality/frost-color-portrait.webp)|[光滑脸颊和唇线收尖](../assets/quality/frost-clay-mouth.webp)|

## 看图顺序

1. 先看全身小图。半睁眼、斜眉和头部倾角应该能从整身读到。检查发丝、配件、鞋底和负形。用 `street` 与 `stereo` 的白模对照全组灰白度，避免某些人物偏黄。
2. 并排看正、侧、背。发束从头皮长出，体积层遮住头底，方向有变化，发丝有收尖。后脑不能只靠零散游丝。下巴圆顺而有体积，嘴角没有黑点和额外的短线。
3. 放大检查领口、袖口、袋盖、织带、扣件、鞋带、鞋底及落地关系。色彩保留材质差别。灰白切换到彩色时，肩宽、头部轮廓、发量和五官位置不能改变。
4. 新角色应保留自己独有的姿态、比例与色板。校准图用来定位可以复用的几何和材料。不要将其当作用户原图、设定偏差豁免或已完成的视觉签审。

## 如需重新渲染

用 `demo --recipe frost --seed 19436239 --out "$sample" --looks both --views "front,back,portrait,mouth" --samples 18 --size 880`。把 `frost` 换成其他起点即可，滑板额外加 `--board`。环绕图用 `show --source "$sample" --out "$html" --calibration --steps 16 --size 960 --samples 12`。不同版本的去噪和色彩管理可能影响细丝与反光。记录 Blender 版本、设备、几何比对结果和看图判断。

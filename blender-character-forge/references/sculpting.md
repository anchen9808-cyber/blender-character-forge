# 造型工具与精修方法

脚本在 Blender 后台执行。入口自动提供工具目录和项目模块路径。按需导入，阅读相应函数的参数说明。写成可按部件重建的生成器，保留用户能在 Blender 直接移动和编辑的网格、曲线、材质、父子层次。复杂模块可分文件，当前项目自命名，避免和工具模块重名。

## 建模约定

`ctx.name / height / palette / brief / study / measure / design / model_dir` 分别为短名、总高、色板、设计说明、测量结果、原始标注、造型参数、当前模型目录。在一次构建中不写入输入目录。以下片段展示参数传递方式。所有几何值都取自新项目，自定义键也由项目定义。

```python
from geometry import Sculpt, Profile

def build(ctx):
    s = Sculpt(ctx)
    d = ctx.design
    for region in d["sections"]:
        s.layer(region["group"])
        m = s.material(region["color"], region["finish"])
        body = Profile(region["rows"], exponent=region.get("exponent", 1.0))
        body.mesh(s, region["name"], m, around=region["around"], levels=region["levels"])
    # 按当前设计添加局部连接、饰面和支点。
    return s.finalize(d["cameras"], notes=ctx.brief["depth"], span=d.get("span"))
```

- `s.point(key)` 取主视图归一 XZ。`s.layer(label,parent)` 选集合并切换父空间，不传父级回到 ROOT。`s.pivot(name,xyz,angles,parent)` 为可旋转空物体，角度为度，XYZ 欧拉角。头部、可拆饰品、衣摆等按连接关系分组。正面参考点要先转换到父空间，不得叠加两次倾斜。头发和脸随头，躯干保持独立。披挂物按实际连接选择父级和分段。
- `s.finalize` 统一缩放至指定米高并落地，只调用一次。特写目标在缩放前的根空间，头部局部点可用 `geometry.local_detail(pivot,xyz,span,az,el,lens=None)` 变换。`az=0` 正面，`-90` 鼻朝屏幕右，`180` 背面，`el` 正值俯看。省略焦距用正交。坐标、厘米、角度、弧度切勿混用。四个标准全身视图由摄影棚提供。另定义至少一个语义化近景，如 `joint`。
- `s.mesh` 接顶点和面，顶点着色函数 `paint(x,y,z)` 返回线性 RGB 或六位 sRGB 字符串。`s.ellipsoid` 使用固定顶点和面序生成经纬环及极点，适合球面和重复制造的小件。`s.loft` 适合简单环形截面。`s.sweep(label,rows,mat,guide=方向,n=环采样数,steps=段间采样,twist=度,grooves=强度)` 沿 `(x,y,z,半宽,半厚)` 生成实心变截面。方向尽量垂直首段切向，检查扭转和回折。`s.strokes(label,paths,mat,width=半径)` 合批细曲线，每条点列为 xyz 或 xyz 加半径倍率。
- `geometry.Profile(rows,exponent=1,relief=None,warp=None)` 每行 `(z,cx,cy,半宽,前深[,后深])`，半径为正，按高度从低到高。`exponent` 小于一趋方，大于一趋尖。`mesh(s,name,mat,around=...,levels=...,paint=...)` 用同一截面场生成外表。`at(方位弧度,z)` 取得变形后的 xyz，`front(x,z)` 取得**自由 warp 之前**的负 Y 表面。若使用自由变形，贴合细节要改用变形后的参数曲面或射线采样。
- `geometry.patch(s,name,fn,mat,nu=...,nv=...,wrap=...,flip=...)` 接 `fn(u,v)` 返回 xyz，u、v 在 0 至 1。法向按 du 叉乘 dv。`finish(obj,subdivide=...,thickness=...,offset=...,bevel=...)` 可给开放面片厚度和边缘倒角，避免重复实体化。默认关闭均匀厚度补偿，若给可展曲面启用 `even_offset=True`，务必检查急转与折返处有无尖刺。`Track` 保形插值不均匀测量行。对于鞋、手、机械关节和不是竖直的体块，切换局部轴或直接写参数面。

## 可选构造示例 · 连续曲面上的五官

只在参考图需要这些结构时使用。`facial_system`、`hair_system`、`clothing` 是可直接调用的几何函数库，仅按工程提供的参数作图。它们不载入样例，也不会启动面部复核。

```python
from geometry import Sculpt, Profile, relief_field
from materials import painted, tint
from facial_system import eye

def build(ctx):
    s = Sculpt(ctx)
    d = ctx.design
    s.layer("Controls")
    pivot = s.pivot("Head", d["origin"], d["angles"])
    s.layer("Face", pivot)
    skin = painted(s, d["skin_key"], kind="skin")
    color = tint(ctx.palette[d["skin_key"]], d["tones"], mask=lambda x,y,z: float(y < d["mask_plane"]))
    face = Profile(d["sections"], exponent=d["exponent"], relief=relief_field(d["forms"]))
    face.mesh(s, "Contour", skin, paint=color, around=d["around"], levels=d["levels"])
    mats = {k:s.material(key, kind) for k,(key,kind) in d["eye_materials"].items()}
    for label, settings in d["openings"].items():
        eye(s, label, face.front, mats, **settings)
    # Add other measured parts, resetting the space for each group.
    s.layer("Body")
    # ... project-specific construction ...
    result = s.finalize(d["cameras"], notes=ctx.brief["depth"], span=d.get("span"))
    if "rig" in result:
        result["rig"]["profile"] = d.get("lighting","neutral")
    return result
```

## 面雕与表情

1. 先沿下颌、口鼻、双颊、眼窝、眉骨、额头、颅顶做截面。脸颊到下巴的曲率和侧面额鼻唇的进退必须由同一面承担。`relief_field` 每项 `(x,z,横向尺度,纵向尺度,向外量[,旋转度数])`。叠加宽的颊垫与窄的鼻梁、鼻尖、鼻翼，眼窝或唇沟用负量。正侧和四分之三角度检查，鼻尖避免球体粘脸。近景采样密度需让最窄起伏横跨多个网格间距。
2. 分别量左右内外眼角、上下睑曲率、虹膜外沿、瞳心到眼角距离和眼白暴露比例。`facial_system.eye(s,label,face.front,mats,center=(x,z),half_width=w,upper=...,lower=...,iris=(dx,dz,r),pupil_ratio=...,bulge=...,lip=...,slope=...)` 使用同一面。`upper/lower` 可为高度或 `f(u)`，u 从左到右为 −1 到 1，返回距倾斜基线的正高度，在两端收合。`slope` 为右角相对中心的高差。`bulge` 控制眼球凸度，`lip` 控制眼缘厚度。虹膜偏移相对开口中心，先做视线再做高光。按实际眼白边界裁切虹膜、瞳孔和高光。闭眼用沿面曲线和眼皮体积，不能把开眼高度硬压成零。
3. `mats` 含 `white,iris,pupil,rim,skin`，可加 `lower,glint,crease`。睑组织使用普通肤色材质。要径向虹膜色时，`iris` 改用 `painted(s,键,kind="iris")` 并向 `eye` 传 `iris_color`。`lids` 是上、下眼缘倍率，`glints` 为相对虹膜中心的 `(dx,dz,r)` 数组，`lashes` 为 `(u,横移,高移,向前长度)` 数组。谨防棚灯和几何高光叠出多组白点。
4. `brow(s,name,front,rows,mat,lift=...,fibers=...,seed=...)` 的行为 `(x,z,半宽)`，沿真实前额安排眉峰和收尾。`lips(s,name,front,rows,seam,upper,lower,volume=...)` 的行为 `(x,z,缝半宽,上唇高度,下唇高度)`，以口角高差传达情绪，张口另建口腔。`marks(s,label,front,discs,mat,lift=...)` 接 `(x,z,横半径,纵半径)`，仅在图中确实出现的局部加。变色和大范围软过渡宜用 `tint`。不要用平面五官贴图。

## 头发、毛簇和连续覆盖

- 先画分缝、发冠、鬓角、发际线、耳前后层与后颈终点。在头空间建 `hair_system.Scalp(center,radii,edge,shape=...)`。`edge(方位弧度)` 返回从顶部量下来的极角弧度。正面方向为零，背向为 π。`sample(a,t)` 返回点、法线，t 从头顶 0 到发际 1。可传 `shape(a,t,pt,normal)` 返回新点和法线。`shell(s,label,mat,inset=...)` 建贴合发底，正值向内缩。发底盖住应覆盖的头皮，同时隐藏于主发束之下。把它单独命名，便于测可见范围。
- `materials.fibers(s,key)` 创建近色组。`g=Groom(s,name,materials,radius=...,filament_factor=...)` 合批。`scalp.comb(g,start=...,end=...,count=...,span=...,half_width=...,half_depth=...,sector=(a0,a1),drift=...,lift=...,flow=...,seed=...)` 在指定根区错落排一层。起止是根部 t，`span` 是延伸长度。回调 `flow(i,phase,a,t)` 返回 `(a,t,法向偏移)`。将两侧、顶面、后脑、颈后分别规划，让上下排错开压住根，避免所有发束朝一个方向梳。
- 正面造型、卷曲、跳起和外轮廓由手工测量的三维引导线决定。`g.lock(guide,axis=...,seed=...,twist=...,sub=...,fibers=...)` 输入至少三个 `(x,y,z,半宽,半厚)`，使用度数扭转。根略埋，腹部饱满，末端变薄并偏离主轴。多段 S 形要同时改变深度。小束、纹槽和游丝顺主势，破除平行条纹。每层换集合前调用 `g.finish()`。只改随机种子不能修补大块漏底。
- 隐藏游丝查看主形，背、斜后、俯、仰和耳后均需发束而非光壳。再开游丝，缩小看是否灰雾，放大看是否穿眼、穿饰件、根部悬空。盔甲、短绒、光头等依原图构造，不强制生发。

## 服装与小件

- 身体、内层、外层、腰头、翻边、缝线按构造分开。量截面与松量，在肩肘、腰胯、膝踝或支撑点改变布料方向。`clothing.folds` 返回可传给 Profile 的 warp，`rows` 为 `(方位弧度,z,角宽,纵宽,每弧度高差,外凸量[,弯曲])`。`lobes` 为 `(频率,相位,幅值,下界,上界,单位高扭转)`。褶峰和褶谷成对出现，受压侧集中，远处衰减。不要均匀噪声替代重力。
- `along(profile,[(a,z),...],lift=...)` 取同一变形曲面上的线，`stitches(s,label,path,mat,pitch=...,width=...)` 按弧长布线。`panel(s,label,front,rows,mat,lift=...,thickness=...)` 以升序 `(z,左x,右x)` 返回面和坐标函数。`binding` 沿该函数滚边。`fastener` 按表面外法线放置凹心件。长带跨曲面用 `shape_transfer.project_band` 逐横排投射到指定支撑物，悬空段用实心扫掠过渡，别穿过接触面。
- 手部先定腕、掌、拇指根和指尖节奏，虚实由姿势决定。鞋子以足长方向多截面控制鞋楦、后跟、鞋口、前掌翘起和底面。两脚核实最低点。接合处在局部打光和斜视下仍要有厚度。金属、玻璃、皮革或机械件按原图再写专用局部几何。

## 材质与摄影棚

`s.material(色板键,种类,rough=...,metal=...,coat=...,spec=...,sss=...,sheen=...)` 自带场景尺度。可选 `clay vinyl skin ceramic rubber enamel brass denim knit hair brow lid lip sclera iris pupil glint`。缺省色为中性测试值，始终读当前色板。`painted(s,键,kind=...)` 只给带 Albedo 属性的面，`tint(base,[(x,z,w,h,color,weight),...],mask=...)` 控制局部色。遮罩应柔和并限制到目标一侧，避免背面重复。

`materials.weave(mat,pitch=...,amplitude=...,contrast=...)` 在对象坐标加微织纹，`grade(mat,saturation=...,gain=...)` 保留原节点。先匹配大明度与饱和度，再用粗糙度、微光泽、织纹、边缘磨损区分材质。高频若闪烁先调尺度和强度。摄影棚以全高控制三点灯、无缝背景和接触阴影，局部灯跟随项目特写。`neutral` 适于中性测色，`warm` 适于暖调。白模保留眼缘、瞳孔与材质微小明度差，另可用统一泥色排查体块。禁止通过隐藏几何或只在一个模式改变形状来优化单张图。

# 从设定图到同系列角色

## 选用部件前

主姿双眼可见时按[面部取点与拟合](../../face/references/face.md)准备眼角、睑缘、眉峰、口角与下颌。基础部件只给初形，原图中露白与遮瞳的关系优先。

适合大头、短躯干、有明显发型和衣装的静态全身角色。先看原画，再按下方部件表选择初形。新图决定头脸、体态、服装与色板。不要把示例人物的测量直接填入新角色。若主姿是大幅跑跳、蹲坐、极侧脸或比例完全不同，改用[自由造型](../../../references/sculpting.md)或重写对应部分。

1. 按[测量表](../../../references/modeling.md)填完整 `measure` 和 `brief`。主框不要含文字、手机控件、旁人或动作库。`measure.points` 至少放五个不同点。必须有 `eye_l`、`eye_r`、`chin`。眼裂中心按画面左右次序。再记 `iris_l`、`iris_r`、`nose`、`mouth`，用同一主视图。若能确定整件衣装最宽处，加入同高的 `body_l` 和 `body_r`，排除手持道具与发梢。按可见色块填写 `measure.swatches` 与 `brief.palette`。
2. 执行 `study --job "$job"`。检查头顶至下巴占全高比例，内置草模适用范围约 19% 至 53%。头戴物或翘发过高要单独估算。单图看不到的深度写明推断。头部斜度源自两眼连线，侧转是由鼻尖偏移估算的初值。遮挡严重时在项目里改正。
3. 只在原始空白工程中执行一次 `atelier --job "$job" --hair "$hair" --outfit "$outfit"`。生成后编辑工程里的构造与参数。保持测量、配色与固定种子可追溯。

## 独立选择零件

|类别|可选起点|
|---|---|
|发型|`knots` 双髻、`cap` 反戴帽与卷发、`spikes` 刺头、`bob` 齐短发、`waves` 波浪、`shag` 蓬松短发、`curls` 卷发、`pony` 马尾|
|服装|`rain` 雨衣、`varsity` 棒球服、`field` 工装、`track` 运动服、`denim` 背带裤、`knit` 开衫、`puffer` 羽绒、`fleece` 绒外套|
|可换下装|用 `--lower` 指定另一套的裤装和鞋。可选 `track / rain / varsity / knit / puffer / fleece`。不选时沿用上衣配套下装。|
|表情|缺省 `neutral`。有依据时显式选 `--mood wary / dry / smirk / cross / curious`。表情只给初值，眉眼、瞳心和唇角按主姿复核。|

配件与雀斑在独立拼装时默认关闭。具体衣片和发型仍包含自己的裁片、领口、结扣等固有设计。选型后逐项删除、改造或重建不合参考的部分。只改名称不会重建结构。

|可选细节|添加参数与适配范围|取消方式|
|---|---|---|
|绒耳罩、耳机|`--earmuffs` 配 pony，`--earphones` 配 bob、shag 或 waves|`--no-headset`|
|发夹、夹克绣章|`--clips` 配 bob，`--bolt` 配 varsity|`--no-clips` 或 `--no-bolt`|
|挎包、雪镜|`--bag` 配 field 或 knit，`--goggles` 配 curls|`--no-bag` 或 `--no-goggles`|
|眼镜、雀斑|`--glasses` 配 shag，`--freckles N` 为每颊采样尝试数|`--no-glasses` 或 `--freckles 0`|
|拉链、袖标或鞋标图样|按上衣分别用 `--motif star-pull`（track）、`--motif sleeve-label`（denim）、`--motif shoe-mark`（field）|示例加 `--no-motifs` 还原素面|
|滑板|`--board` 添加独立板体，检查 `design.board.at / tilt / scale` 和接地|省略参数|

## 上下装的对接

`--outfit` 选择上衣及其默认配套。上衣和目标下装都可拆时才加 `--lower`。下装包含鞋，以便保留裤脚和鞋帮之间原来的关系。外套配饰跟随上衣，裤装调用自己的材质表。整体设计的 `field` 和 `denim` 没有单独的下装接口。

混搭时使用两块版型自身的腰线高度做初步对接，保持脚底基线不变。它不会读入任何角色坐标。项目中另有 `design.lower_fit.width / depth / height` 和 `Fit | lower assembly` 支点。对照原图并用同一机位看正侧背，优先排查腰头外穿、下摆间隙、裤脚和鞋被拉长。身材差异大时，重做裤身的截面与衔接，勿把整体缩放当作最终裁剪。

## 项目中的主要控制

`atelier` 将模块复制到工程中。`parts.py` 明确实际发型、上衣与下装的 Python 入口。`character.py` 负责装配。只改 `design.hair`、`outfit` 或 `mood` 的文字不会重写这些模块或已计算的五官。部件使用造型网格单位，`height_m` 另控制米制整体尺寸。

|问题|首选控制与复查方式|
|---|---|
|头太大、歪头方向错|`head_scale` 是三轴倍率，先等比。`face.org` 定头部原点，`face.tilt` 是三个角度。检查鞋底到下巴、两眼连线和发饰顶点。|
|脸胖或出现棱角|先比不含头发的颊宽和下颌转折。小幅调 `face.scale[0]`、`jaw`、`volume`。保留 `jaw_blend=1` 的连续弧线。必要时在 `roundjaw.py` 和 `features.py` 修改整段相切轮廓。不得只拉一个控制环。检查正脸、斜侧、仰视和背光边缘。|
|眼神不像|`face.gaze` 的 `"-1"` 和 `"1"` 分别是画面左、右眼。每行是眼中心横向位置、半宽、虹膜横纵位置参数、虹膜半径、上睑高度、倾角参数、拱度、下睑落差。联调 `eyebrow`、`lid_width` 和 `glower`，先查上下睑遮挡，再看瞳心和眉峰。|
|嘴角黑点或分叉|`face.lip` 依次是中心横向及高度、半宽、二次弧度、左右不对称、三次项。用 `lip_width` 控线宽。检查贴脸深度、重复曲线、封口及口角阴影。只保留一条两端渐细的唇线。放大 `mouth`，同时看白模和彩模。|
|发梢塑料感或后脑露底|先定位发际线、头皮和大体积，再用重叠主束、次束、发尖细丝。`spikes / waves` 有 `groom_origin`、`groom_scale`、`density`。其他发型按实际发束模块修改。查看 `rear34 / rear / crown`。发梢收细且有方向，根部必须有覆盖。|
|衣身不贴合|`body.width / depth` 调整服装挂点。`outline_width` 来自明确标注的最大投影宽，额外自动倍率限在 0.84 至 1.16。改变衣长、衣摆、口袋和袖子要动具体衣片。检查手、肩、下巴、背带承重和鞋。|
|小配件缺失|在项目模型目录新增 `custom.py`。`sculpt(b)` 可用 `b.set("30   Badge", parent)` 后调用 `b.ball / b.panel / b.tube / b.box`。头饰挂 `b.head`。`assign(p,o,i,n,m)` 为新组返回 `(材质名, 六位色, 介质)`，可加第四项参数字典。编号从 30 起，避开滑板组 41 至 44。两套外观用相同几何。|

## 保持白模和上色质量

白模统一中性灰白材质、统一曝光和灯光。眼缘、瞳孔、头发、衣料等通过灰阶和粗糙度体现层次。核对背面与阴影区域，不能让一部分角色呈奶黄色。渲染白模时仍需保留材质分区，避免后续上色要重新切几何。

色板写进 `brief.palette`，颜色用 `"#RRGGBB"` 或 `"RRGGBB"`。可用角色包括下表各项。不同部件只读取与自身相符的项目。

|控制|检查重点|
|---|---|
|`hair / root / tip`|先设 `hair` 再单独设根、梢。深发仍能读到发束走向，亮丝不发白。|
|`skin / iris / lip / freckle`|保留面部体积、鼻颊暖色、下睑遮挡、唇线和有依据的雀斑。|
|`outer / inner / bottom / bag`|上衣、内搭、下装、包带分区，保留纤维、压线、磨损和金属件。|
|`accent / clip / rib / drawstring / headset`|条纹、夹子、罗纹、抽绳、耳机独立控制。检查浅色条纹是否错误覆盖口袋、手腕或发夹。|
|`shoes / sole / laces`|分开鞋面、鞋底、鞋带和眼扣。皮面、帆布、橡胶需要不同反光。|

这是保留明暗差的重染，屏幕像素不一定等于输入数值。单件偏色先读项目中的 `dye.py / pattern_color.py / cloth_paint.py / groom_paint.py` 等实际模块，按完整材质标题在 `design.chips` 覆盖。复杂混合材质再调对应节点和属性。上色迭代必须看 `portrait / eyes / mouth / contact / boots`，不可借换光源掩盖偏差。


## 把发流与织纹带到新角色

新建的 atelier 工程带有 `surface_details.py`。按当前图稿选择使用，每个角色另画引导线。可以分别在工程的梳发和服装着色函数中调用。

```python
from surface_details import guide_from_front, lock_group, crossed
from fibres import Comb
import random

# samples 为原画像素 x、y 和根据侧面估计的头部局部纵深。
# matrix 是建模时头部局部到世界的 4×4 变换，比例须和 px_per_unit 一致。
guide = guide_from_front(samples, matrix, axis, bottom, px_per_unit,
                         elevation=front_degrees, target_z=orbit_height)
comb = Comb(b, guide_id, "Temple sweep")
rng = random.Random(b.d["seed"] + guide_id)
lock_group(comb, rng, guide, width=2.3, n=9, spread=6.0, phase=0.75, fly=True)
comb.flush()

# 用在已有底色连接的织物材质上。不会改变几何。
fabric = crossed(fabric, strength=0.10)
```

- `guide_from_front` 从头部矩阵反算引导点。侧面估算决定深度，避开耳廓、头皮和镜架。先在粗模上标记额角、外耳、末端和两个转折。检查正面外轮廓、侧面穿插与脑后衔接。
- `lock_group` 接收同一坐标系的三维点，主束用 `fly=False`，有弹性的外缘可用 `fly=True`。根部藏进已有头发，外卷变成粗环时减少主束宽度、拆散末端、增加细游丝。用不同的引导线控制前后层。避免将每束重复绕成等大的波浪。
- `crossed` 在已有纤维方向和法线之上叠加经纬线，浅棉料可从 0.06 起、暗色夹克可从 0.14 起。取景较远出现干涉纹时减弱或调整两组 `axes`。拉链、徽章、罗纹和袖带各自观察，转弯处的条纹最好沿袖片同一截面采样。
- 颜色改动后复核深根、发梢、眼皮和鼻尖。若着色显露了结构问题，先签署本轮 `revise / geometry`，再同步重建两套。只改配色选 `material`。

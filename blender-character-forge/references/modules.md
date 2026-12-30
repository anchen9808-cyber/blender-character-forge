# 组件、导出与维护

整个包只注册一次 `blender-character-forge`。每个模块仅有 `GUIDE.md`、清单和自己的资源。`modules` 显示本地实际可用项，`modules --json` 给出依赖、文件数、字节数和入口。

|组件|直接依赖|启用时机与代码边界|
|---|---|---|
|core|无|主入口、当前工程、量图、几何及材质函数、摄影棚、对照、评审、复建、常规展示、校验与导出。只含空白生成器，不含部件造型和样图。|
|face|core|按工程显式选择面部对照，兼容曲面可另做拟合。命令 `facefit / faceproof`。|
|atelier|face|显式调用 `atelier` 时将选中的部件写入新工程，保留此风格的特定几何。|
|examples|atelier|显式调用 `demo` 或用 `--recipe`。示例设定、装饰表和校准图均在此模块。|
|studio|atelier|`studio` 的烘焙与专用网页适配，另需可信 Forma。常规 `show` 不依赖该模块。|
|host|core|可选 `astra` 本地环境检查，与项目造型无关。|

## 从当前包裁剪

在已解压的根目录运行。`$zip` 和 `$newDir` 是新的包外绝对路径。目录输出的最后一级必须叫 `blender-character-forge`。每条命令用不同的输出路径。若只做清单和拆包且机器没有 Blender，直接使用 Python 3.10 或更高版本执行 `python -I -B -X utf8 scripts/workflow.py modules`，或将 `modules` 换成下列 `split` 参数。

```powershell
& .\scripts\run.ps1 modules
& .\scripts\run.ps1 split --with core --out "$zip"
& .\scripts\run.ps1 split --with "atelier,host" --out "$newDir"
```

`--with` 默认 `core`，`all` 表示当前包已带的全部模块。依赖自动补齐。只装核心时不能从中找回缺失模块，需从完整版重新导出。输出会核查文件、路径和字节，不覆盖现有目录或 ZIP，不联网。先在独立目录 `check` 和 `doctor`，再按[迁移流程](portability.md)安装。不要把几个同名 Skill 放在发现路径，也不要把两个版本直接覆盖合并。

## 增加能力时的边界

1. 新角色只改包外工程的 `measure / brief / design / build(ctx)`。重复需要的几何算法提取成以参数为输入的函数。未经确认的头身比、表情、坐标、颜色和故事设定不得写入主入口。
2. 只服务某类造型的算法和约束放入对应模块。使用模块之前检查适用条件。为缺席、选用、不兼容三种情况做测试。被用户选中的新示例进入独立示例库，不能在导入模块时给工程播种。
3. 增删文件时对应更新 `assets/core-files.json` 或 `modules/名称/module.json` 中的相对路径，描述文件本身不列入。示例图另按 `project_io.fingerprint` 校验。新增模块时在 `scripts/components.py` 登记依赖与命令，在 `workflow.py` 做按需分派，保持核心可单独导入。代码约定变化应同步版本和依赖检查。
4. 在空白路径分别试装最小、含目标模块和完整组合。跨组合复核同一自由工程的构建、投影和校验。新模板用不同角色验证。样例生成、复建通过与新参考还原分别报告。

旧版已签工程保留同版运行时。`split` 只裁剪 Skill，不会迁移、重签或改变工程。

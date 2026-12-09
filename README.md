# physics-pdf-to-latex

> **国内地址（Gitee，推荐）：** https://gitee.com/asdsay/physics-pdf-to-latex
> **技能包下载：** https://gitee.com/asdsay/physics-pdf-to-latex/releases
> **海外镜像（GitHub）：** https://github.com/DodgeHo/physics-pdf-to-latex

为 **一点物理（TapPhysics）** 服务：把**高中物理试卷 PDF**（含 docx 转出的 PDF、手机拍的扫描件）变成能**整套导入题库**的 LaTeX，同时也能把**一张题目截图**变成能直接粘贴的一道题。

两类产物：

| 你手里的东西 | 产出 | 拿去干什么 |
| --- | --- | --- |
| 一份试卷 PDF | `<卷名>.tex` + `images/` + 问题记录 | 拖进软件的「整卷导入」，一整卷变成自建题 |
| 一张题目截图 | 两段文字（信息卡 + 可粘贴块） | 粘进「新增题目」的题干框，点「智能拆分」 |

---

## 一、整卷导入

### 它比"转个 LaTeX"多做了什么

一份能导入的 tex，光有题干和选项不够。它还必须带上：

- **卷标题、年份、卷别标签** —— 软件靠这三样生成题目的唯一编号（`2025-桂林一模-7`），编号错了整卷会和题库里的旧题撞车；
- **每道题的题型** —— 决定答案怎么存（选择题存字母，计算题存文字），猜错就得手工改；
- **每道题的模块与二级模块** —— 按题库现有的 21 个模块 / 148 个二级模块判定，判错这题在模块筛选里就查不到；
- **分值**（能认出来就填，认不出留空）；
- **每题独立推导的答案与解析**。

所以这个技能不只是"把 PDF 转文字"：它会读卷面大标题来分段定题型、按模块分类表逐题归类、从答案 PDF 里抄一张答案对照表、再把解析自己重写一遍。

### 用起来是这样的

1. 把试卷 PDF（以及配套的答案 PDF，如果有）交给 AI，说一句：

   > 用 physics-pdf-to-latex 把这份卷子转成整卷导入用的 tex，模块按题库的 v2 分类判。

2. AI 会产出 `tex输出/桂林一模/桂林一模.tex` 和同级的 `images/`，外加一份 `_notes/桂林一模.md` 告诉你哪几题有问题。
3. 打开软件的「整卷导入」，选那个 `.tex`，确认一下识别出来的题目列表，点导入。
   这个页面里也放了本技能的下载入口——换台电脑、或者把技能推给别人时，不用再回这里找链接。

### 卷标题和标签怎么定

| 卷面标题 | 标签 | 生成的题目编号 |
| --- | --- | --- |
| 2025年广西桂林高三一模物理试卷（第一次跨市联合） | `桂林一模` | `2025-桂林一模-7` |
| 2025年贵州省贵阳市高三一模物理 | `贵阳一模` | `2025-贵阳一模-7` |
| 2025年高考物理（湖南） | `湖南卷` | `2025-湖南卷-7` |

标签里不能有空格和斜杠（它进主键）。

### 格式契约

导入器读什么、写什么，全在 [`references/tex-import-contract.md`](references/tex-import-contract.md) 里。要点：

```latex
% @paper 2025年广西桂林高三一模物理试卷（第一次跨市联合）
% @year 2025
% @label 桂林一模

% @q 1 type=单选题 score=4 module=近代物理（含波动光学） sub=天然放射现象与核反应方程式
\noindent 1. (2025-桂林一模-1) 题干……（ ）

A. 选项一

B. 选项二

答案：C

解析：……
```

元数据放在 `%` 注释里，正文只写人能读的内容。图片用 `images/x.png` 相对路径，整个卷目录一起拷。

---

## 二、单题截图

发一张截图，说一句"这道题"，AI 回两段：

```
题型：单选题　分值：4 分　模块：曲线运动 / 平抛运动

​```
题干……（ ）

A. ……

B. ……

答案：C

解析：……
​```
```

第一段是给人看的信息卡（题型、分值、模块、要不要配图），第二段是可粘贴块。**全选代码块 → 粘进题干框 → 点「智能拆分」**，题干、选项、答案、解析四段就自动分好了。

规则细节（12 条死条件、缺项怎么处理）见 [`references/single-question.md`](references/single-question.md)。

一句话：截图没印答案它也照推（信息卡会标「独立推导，请复核」），只有题面本身不全才留空。

---

## 答案口径（重要）

- 答案以**源答案键**为准，解析自己重写，不因"算得更顺"改答案。
- 源无答案时自行推导，并在问题记录标注"需人工复核"。
- **网络只提供题干**：缺题面可用公开真题补齐并注明来源，但答案与解析不照抄网络答案册，网络答案只用于比对，差异双向登记。
- 缺题、缺选项、缺数据一律如实登记，不编造；缺题按源题号跳号。

---

## 安装

> 国内网络直接用 Gitee：**https://gitee.com/asdsay/physics-pdf-to-latex/releases**（打不开 GitHub 的时候来这里，同一份代码）。
> GitHub 是镜像，两边内容同步。

### 方式一：让 AI 自动安装（推荐）

把下面这句话发给 AI，它会主动克隆 / 读取仓库并完成安装：

> 到 https://gitee.com/asdsay/physics-pdf-to-latex 下载仓库，把 `physics-pdf-to-latex` 文件夹放到我的用户技能目录（`.user_skills`）。

### 方式二：手动安装（ZIP 解压，最省事）

1. 打开 https://gitee.com/asdsay/physics-pdf-to-latex/releases ，在最新版本的「下载」里取源码包（`.zip` 或 `.tar.gz`）。
   也可以直接克隆：`git clone https://gitee.com/asdsay/physics-pdf-to-latex.git`
2. 解压后，把整个 `physics-pdf-to-latex` 文件夹复制到你的 AI 工作区的用户技能目录：

   ```
   <工作区>/workspace/.user_skills/physics-pdf-to-latex
   ```

3. 重启 / 新开一轮对话，技能即被识别。

装好后在对话里说一句「用 physics-pdf-to-latex 把这份卷子转成 tex」，AI 就该认得这个技能了。

---

## 目录结构

```
physics-pdf-to-latex/
├── SKILL.md                        # 技能入口与三种模式（AI 读取）
├── README.md                       # 本说明文件（人类阅读）
├── references/
│   ├── tex-import-contract.md      # ★ 导入契约：卷元数据、@q 注释、落库字段映射
│   ├── taxonomy-v2.md              # ★ 题库 v2 模块分类（21 模块 / 148 二级模块）
│   ├── single-question.md          # ★ 单题截图的输出规则（12 条死条件）
│   ├── workflow.md                 # 整卷九阶段详细操作
│   ├── batch-spec.md               # 批量成卷规范（隔离、并行、验收）
│   └── mathlive-format.md          # MathLive 格式硬规范
└── scripts/
    ├── prep.py                     # 一键：预览 + 自动裁图 + 编号总览
    ├── probe_pdf.py                # 探查 PDF：页数/文字/图片/绘图 bbox + 预览图
    ├── qfig.py                     # 按页裁出全部图形区域（pNN_k.png + _figs.json）
    ├── sheet.py                    # 裁图拼成带文件名的 _sheet.png 总览
    ├── compose.py                  # 2–4 张选项小图合成带 A/B/C/D 标签的单图
    ├── crop_images.py              # 按 JSON 清单精确裁切（已知 rect 时用）
    └── verify_tex.py               # 校验：卷元数据、@q 注释、正文 id、模块名、图片、违禁命令、
                                    #       选项/答案自洽、核素上下标、答案段图片、模块关键字、未引用图片
```

---

## 快速开始

```bash
# 1) 探查 + 自动裁图 + 总览
python scripts/prep.py "桂林2025届高三一模物理.pdf" "桂林一模" --root "D:\试卷批次"

# 2) 答案 PDF 也探一遍（只是要读图，不裁图）
python scripts/probe_pdf.py "桂林2025届高三一模物理_答案.pdf" "桂林一模_ans"

# 3) 读 _sheet.png 判归属，读 preview/page_N.png 转写，写成 桂林一模.tex

# 4) 校验（须 OK）
python scripts/verify_tex.py "桂林一模.tex"
```

纯扫描件（文字层为空）加 `--scan`，会额外输出 3.6x 整页图。docx 源先用 Word COM 转 PDF：`$doc.SaveAs2($out, 17)`。

旧格式（没有 `@paper` / `@q` 注释、正文带 `(题型)`）仍然能校验，加 `--allow-v1`。

---

## 运行依赖

- Python 3.9+
- 第三方库：`pymupdf`、`Pillow`

```bash
python -m pip install pymupdf Pillow
```

---

## 输出约定

```
tex输出/<卷名>/<卷名>.tex        # 成稿
tex输出/<卷名>/images/*.png      # 配图（相对路径引用，整个目录一起拷）
tex输出/_notes/<卷名>.md         # 问题记录（五栏：源 / 题数·配图 / 校验 / 问题）
```

- 表格用 `array` 环境；选项分行书写；核素写成 `${}_{90}^{232}\mathrm{Th}$`。
- 题间源码留空行（至少一个）；填空直接写裸下划线；禁用 `\quad`、`\qquad`、`\vspace`、`\hline`、`itemize`、`enumerate`、`\ce`、`align`、`tabular`、`\textbf`、`\_`。

完整规范见 [`references/mathlive-format.md`](references/mathlive-format.md)，整卷流程见 [`references/workflow.md`](references/workflow.md)，批量见 [`references/batch-spec.md`](references/batch-spec.md)。

---

## 适用范围

面向**高中物理 / 高考真题 / 各地模拟卷**。其它理科试卷（化学、生物）可参照调整公式与图表规范；化学方程式如需 `\ce` 风格，需另行扩展。

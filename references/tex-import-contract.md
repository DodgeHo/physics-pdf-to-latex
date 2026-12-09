# 整卷 tex 导入契约

这份文件是 **skill 与题库导入器之间的接口**。skill 按这里写的格式产出 `.tex`，导入器按这里写的规则解析。任何一边改格式，另一边必须同步。

契约的目标只有一个：**一份 tex 目录拖进软件就能成为一整套「自建题」，不需要人工在界面上改字段**。

---

## 一、目录结构

```
<卷名>/
├── <卷名>.tex          # 成稿，唯一入口
└── images/             # 配图，与 tex 同级的相对路径
    ├── q01_fig1.png
    └── q03_A.png
```

图片一律用**相对 tex 所在目录**的路径引用：

```latex
\includegraphics[width=0.35\textwidth]{images/q01_fig1.png}
```

不用绝对路径。绝对路径换台机器（或把卷子发给别人）就全断，而导入流程本来就是「打包 / 转发 / 另存」的。

导入器拿到用户选的 `.tex` 之后，**以该 tex 所在目录为基准**解析所有相对路径去找 `images/`。图片不需要单独打包——导入时会被拷进题库的 `media/` 并按 sha256 去重，进了库就跟 tex 无关了。

**图片只能放题干里。** `答案：` / `解析：` 段落里出现的 `\includegraphics` 导入器不会收，会被静默丢掉——正文写着「电路连接见下图」，结果没有下图。答案需要用图说明的（接线图、受力分析图、光路图），要么把图挪进题干当「图 4」，要么把结论写成文字（「R₁ 与 RG 串联后接在 1、2 两端」）。`verify_tex.py` 的第 11 项会直接判 FAIL。

---

## 二、文件头：卷元数据

tex 的第一段（必须是文件开头，前面允许有空行和普通注释）：

```
% @paper 2025年广西桂林高三一模物理试卷（第一次跨市联合）
% @year 2025
% @label 桂林一模
% @source 桂林2025届高三一模物理.pdf
```

| 键 | 必填 | 含义 | 映射到题库 |
| --- | --- | --- | --- |
| `@paper` | 是 | 试卷完整标题，照抄卷面 | 导入时给人看的批次名 |
| `@year` | 是 | 年份，四位整数 | `questions.year`，也是 `question_id` 前缀 |
| `@label` | 是 | 卷别标签，`question_id` 的中段 | `questions.province` / `display_question_id` 中段 |
| `@source` | 否 | 源 PDF 文件名 | **不落 `source_file`**，只进批次元信息供溯源显示（见第六节） |

**`@label` 怎么定**：取「地市/省份 + 考试名简称」，不要带「卷」「物理」「年」这些字。

| 卷面标题 | `@label` | 生成的 `question_id` |
| --- | --- | --- |
| 2025年广西桂林高三一模物理试卷（第一次跨市联合） | `桂林一模` | `2025-桂林一模-7` |
| 2025年贵州省贵阳市高三一模物理 | `贵阳一模` | `2025-贵阳一模-7` |
| 2025年高考物理（湖南） | `湖南卷` | `2025-湖南卷-7` |
| 2026届高三物理模拟卷（二） | `模拟卷二` | `2026-模拟卷二-7` |

`@label` 里不要出现 `/`、`\`、`(`、`)`、空白 —— 它会进主键。中文、阿拉伯数字、`-` 都安全。

---

## 三、每题的元数据

每题一行注释，**紧贴在 `\noindent` 上一行**：

```
% @q 1 type=单选题 score=4 module=近代物理（含波动光学） sub=天然放射现象与核反应方程式
\noindent 1. (2025-桂林一模-1) 题干文字……
```

| 键 | 必填 | 取值 | 映射到题库 |
| --- | --- | --- | --- |
| `@q N` | 是 | 题号，与正文 `\noindent N.` 一致 | — |
| `type` | 是 | `单选题` `多选题` `填空题` `实验题` `计算题` `其他` | `questions.question_type` |
| `score` | 否 | 正整数（分） | `questions.max_score` |
| `module` | 否 | 见 `taxonomy-v2.md` 的 21 个模块名 | `questions.module` / `taxonomy_tags[0].module` |
| `sub` | 否 | 见 `taxonomy-v2.md` 的二级模块名 | `questions.sub_module` / `taxonomy_tags[0].sub_module` |
| `topic` | 否 | 自由文本，**只能放在行末**（可含空格） | `questions.topic` |

规则：

1. **值里不能有空格**（`topic` 除外，它必须在最后）。模块名、二级模块名本身都不含空格，所以这条不会误伤。
2. **认不出来就不写这个键**。不要写 `score=`、`module=` 这类空值，也不要编一个。缺 `score` 就是 `max_score=NULL`，缺 `module` 就让用户自己选——**宁可缺，不可编**。
3. `type` 必须写。题型是整卷导入里唯一不能猜的字段（选项存不存在、答案怎么存都取决于它）。真判不出来写 `其他`。
4. 一道题有多个模块标签时，主标签写在 `@q` 行里，其余用 `@qtag`：

```
% @q 9 type=计算题 score=14 module=电磁感应 sub=电磁感应中的能量问题
% @qtag 9 module=磁场 sub=安培力与左手定则
```

`@qtag` 的 `N` 指向所属题号。顺序即优先级（`rank` 从 1 递增）。

---

## 四、正文骨架

```
\section*{2025年广西桂林高三一模物理试卷（第一次跨市联合）}

共 15 题

% @q 1 type=单选题 score=4 module=…
\noindent 1. (2025-桂林一模-1) 题干……（ ）

A. 选项一

B. 选项二

C. 选项三

D. 选项四

答案：D

解析：……



% @q 2 type=多选题 score=6 module=…
\noindent 2. (2025-桂林一模-2) 题干……（ ）

A. ……

答案：BC

解析：……
```

硬性要求：

- 每题的正文以 `\noindent N. (year-label-N) ` 开头，**这一行的括号内容和题号必须与文件头、`@q N` 一致**（`verify_tex.py` 会逐题核对，不一致直接 FAIL）。
- 题号用**源卷题号**。源卷缺题就跳号，不要补占位题。
- 选项每行一条，`A. ` / `B. ` …，标签后一个空格；题内选项之间空一行，题干与第一个选项之间空一行。
- 选择题题干末尾写 `（ ）`（全角括号，中间一个全角空格）。
- 答案行 `答案：…`、解析行 `解析：…`，各自独占一行的行首，不加粗、不加编号。
  - 选择题答案只写字母：`答案：BD`。
  - 非选择题答案写在一行内，多小问用空格分隔：`答案：（1）0.5 m/s （2）2 J`。
- 题与题之间在源码里留空行（**至少一个，推荐两个**）。导入器按 `% @q` 标记切题，空行数不影响解析，纯粹为了人读。
- 文件末尾留一个换行，不要以半行结束。
- 不要写 `\textbf`、`\quad`、`\vspace`、`\hline`、`tabular`、`itemize`、`enumerate`、`align`、`\ce`、`\_`（`verify_tex.py` 会拦）。

### 公式与表格的定界符（导入器硬要求）

软件里的正文渲染**只认 `$…$`**，没有 MathLive 那样「一个字段就是一块公式」的上下文。所以：

- 任何公式、任何 `\begin{array}…\end{array}` 表格，都必须整块包在 `$…$` 里。裸写 array 会被拆成「一个公式命令 + 一堆正文」，卷面上就是红色的 `\begin{array}{c|c}` 和 `&460W`。
- 表格单元格里的中文必须包 `\text{…}`——数学模式直接吃汉字，KaTeX 报错。
- 这两条由 `verify_tex.py` 第 12 项检查。

选项行里可以放图（`A. \includegraphics[…]{images/q04_A.png}`）：导入器会把这张图挂回该选项，不会当正文显示。**只有** `答案：` / `解析：` 段里的图会被丢掉。

题干里不要重复写题型、分值、模块、题目 ID —— 这些都在 `@q` 注释里，正文重复一遍会在导入后变成题干的一部分。

---

## 五、映射总表（导入器怎么落库）

| tex 里的东西 | 题库字段 | 备注 |
| --- | --- | --- |
| `@year` + `@label` + `@q N` | `question_id` = `display_question_id` = `{year}-{label}-{N}` | 与手工新建题目的命名规则完全一致 |
| `@paper` | 批次元信息（导入历史里显示） | 不入主键 |
| `@source` | 批次元信息 | 不落 `source_file` |
| **用户确认后的 年份 + 卷名** | `source_file` = `{year}-{label}` | 整卷聚合键，见第六节 |
| `type` | `question_type` | |
| `score` | `max_score` | 缺省 `NULL`。整卷没有分值标注时（很常见）全卷省略，导入后靠确认页按题型批量补或逐题改，见 6.6 |
| `module` / `sub` | `module` / `sub_module` + `taxonomy_tags[0]` | `taxonomy_version='v2'` |
| `@qtag` | `taxonomy_tags[1..]` | `rank` 递增 |
| 题干（含 `$…$`） | `stem_latex` | `$…$` 原样保留，编辑器认这个写法 |
| 选项块 | `options_json` + `answer_mode='structured'` | 有选项就必须是结构化答案，否则保存时 `options_json` 会被丢掉 |
| `答案：BD` | `choice_answer.labels=['B','D']` | 仅当 `type` 是单选/多选且选项存在 |
| `答案：…`（非选择题） | `answer_latex` | 原样 |
| `解析：…` | `solution_latex` | 原样 |
| `\includegraphics{images/x.png}` | `question_media` 一行 + `[[image:v1:{"path":"media/<sha256前12>.png"}]]` | 图片按 sha256 去重落 `media/`，正文原位替换成 token |

导入后的固定标记：

- `question_manual_reviews.status = 'corrected'` —— 这样 Beta 变体也能看见（Beta 只放行 `corrected`）。
- `question_catalog_visibility.catalog_visibility = 'public_beta'` —— 否则 `catalog_visibility_filter` 会把它过滤掉，题导进去了但在列表里找不到。
- 因为 `question_id` 不在 `release_baseline` 里，前端会自动判定为**自建题**，标题显示为棕色，不需要额外字段。

---

## 五之二、落库走哪条路（给实现者）

题库里**已经有**一套自定义题导入：`import_beta_custom_question_package`。

- 包结构：`manifest.json` + `images/<relpath>`；清单里每题有 `questionId` / `kind` / `sha256`，图片有 `path` / `sha256` / `sizeBytes`。
- `kind: "custom"` 的题会写 `manual_review.status='corrected'`、`catalog_visibility='public_beta'`、`lane='beta_package_import'` —— 正好是自定义题要的三样。
- 图片按 sha256 落 `user_image_dir`，正文里的 `[[image:v1:{"path":"media/<sha>..."}]]` 由它校验。
- 已处理：与 release 内置题库 id 冲突拒绝、图片哈希校验、图片未注册拒绝、导入失败回滚并清理已落盘图片。

所以 A2 不需要新写一套插入逻辑，只需要一个 **tex → 这个包** 的转换层：解析 tex、按第五节映射成题目对象、把 `images/` 收进包、生成 manifest。导入、校验、回滚全部复用现成的。

「整卷删除」的批次身份用 `questions.source_file` 承载（值 = `{year}-{label}`），不新增表。细节与撞车处理见第六节。

### 五之三、转换层的实现要点（已经落地，改代码前先看这段）

转换层在题库仓库 `app/src-tauri/src/tex_paper.rs`，命令在 `commands.rs`（`preview_tex_paper` / `import_tex_paper` / `list_imported_papers` / `delete_imported_paper`）。下面几条是踩出来的结论，改格式时别踩回去：

1. **题目对象必须用 `BetaPackageQuestion` 构造，不能自己拼 JSON**。清单里的 `sha256` 是 `sha256(serde_json::to_vec(question))`，即按字段声明顺序的紧凑 JSON。字段顺序一改，所有已导出的包全部作废。
2. **图片落 `media/<sha256 前 12 位>.png`**，与题库现有图片同一命名，同一张图天然去重。导入器遇到同名不同内容会直接拒绝，这是保护不是 bug。
3. **正文里的图片位置靠 `[[image:v1:…]]` token 表达，媒体行的 role 必须是 `source_figure`**。写 `stem_figure` 的话详情页会先渲染题干 token、再额外渲染一遍该角色的图，图会重复两遍（渲染用的角色是 `stem_figure*`，`source_figure` 只归档不渲染）。
4. **`\includegraphics[width=…]` 的宽度不要折算成像素**。token 里 `width:null` + `scale:100`，让图片按自然尺寸显示、由容器限宽。不同 DPI 的裁图折算成固定像素后大小差很多。
5. **`@qtag` 要自己写 `question_taxonomy_tags`**。`import_beta_custom_question_package` 只写 `questions.module` / `sub_module`，不写标签表；多模块的次标签得在导入事务里补（`rank` 从 1 起，`CHECK` 限制最多 3 条）。
6. **`source_file` 由导入器的新增参数传入**。原命令把 `source_file` 写死成空串，整卷导入必须改成 `{year}-{label}`，否则整卷删除和导入历史都没有聚合键。
7. **覆盖导入不先删**：同 id 走 UPSERT（导入器对 `kind:"custom"` 且已存在的题本来就是 UPDATE），导入成功后只删「新卷里没有的旧题号」。反序先删的话，解析/图片/哈希任一处失败，原卷就没了。


## 六、批次身份与冲突处理

### 6.1 一批卷怎么被认出来

`questions` 表没有"卷"的概念，所以用 `source_file` 承载批次身份：

```
source_file = "{year}-{label}"
```

例如 `2025-桂林一模`。整卷删除就是 `DELETE ... WHERE source_file = '2025-桂林一模'`，导入历史就是 `GROUP BY source_file`。

为什么不用 `@source`（源 PDF 名）：源文件名不稳定（用户可能改名、可能两个 PDF 拼成一卷），而且历史数据里 `source_file` 存的是 `2016年高考物理（上海）.pdf` 这类文件名，混用会把新旧两套语义搅在一起。新批次一律写成 `{year}-{label}` 形式，一眼能和老数据分开。

`@source` 仍然必须写，但它只进批次元信息（导入历史里显示"这卷是从哪个 PDF 来的"），不落 `source_file`。

### 6.2 导入确认：年份和卷名可改

导入页在列完识别结果之后、真正写库之前，必须让用户能改**两项**：

- **年份**
- **卷名**（即 `@label`）

这两项直接决定 `question_id = {year}-{label}-{N}`，所以：

1. 界面上改完之后，**所有 id 按新值重拼**；
2. tex 正文里 `\noindent N. (2025-桂林一模-1)` 的括号段**只用来校验和解显示，不作为 id 来源**。用户把年份改成 2024 之后，这一题的 id 必须是 `2024-桂林一模-1`，不能照抄正文里的 `2025-...`；
3. 改完之后立刻重算「哪些 id 会撞车」，把结果显示在确认页上。

如果 tex 正文括号段和 `@year`/`@label` 不一致，那是 skill 的 bug（`verify_tex.py` 会拦），导入页按确认值走、并在结果页记一条提示就够了，不要因此拒绝导入。

### 6.3 撞车：覆盖或改名

同名卷已经存在（`source_file` 相同，或有任一 `question_id` 撞库）时，**不要静默拒绝，也不要自动加后缀**，给用户两个选项：

**选项一 · 覆盖**

- 先弹二次确认，明确写清「将删除原卷全部 N 道题及其手工修改，再写入新内容」；
- 确认后：删掉 `source_file = {year}-{label}` 的全部题（连同 `question_manual_reviews`、`question_taxonomy_tags`、`question_choice_answers`、`question_media` 等关联行），再导入新内容；
- 整个过程一个事务，失败回滚到"原卷还在"的状态；
- 被删的题里如果有 `manual_review.status='corrected'` 且 `content_hash` 与当前内容不一致（用户手工改过），二次确认里要单独点名"其中 K 道题你手工修改过"。

**选项二 · 改名**

- 回到 6.2 的确认页，允许改年份和卷名；
- 改到不撞车 → 正常导入；
- 改完还撞 → 重新给出这两个选项，不要死循环在"请输入新名字"上。

「撞车」的判定范围要包括 release 内置题库：`question_id` 撞内置题目时，只有"改名"这一条路（内置题不能覆盖）。

### 6.4 覆盖的执行顺序（容易出事，写死）

现成的 `import_beta_custom_question_package` 遇到 id 冲突会**直接拒绝**，所以"覆盖"不能指望导入器自己让路，必须按下面的顺序：

1. **先把新包构建完并自校验**（manifest、图片哈希、id 集合），此时还不写库；
2. **删除旧卷前先落一份备份**（题目行 + 关联行导出成 JSON，放 `migration_backups/` 或临时目录）；
3. 删旧卷（一个事务）；
4. 调导入器写新卷；
5. 第 4 步失败 → **用第 2 步的备份把旧卷写回**，然后把错误报给用户。

不要反过来（先删再解析）——解析失败、图片缺失这类问题在删除之后才暴露，用户就只剩一个空库。

删除范围：`source_file = {year}-{label}` 的全部题，以及 `question_manual_reviews`、`question_taxonomy_tags`、`question_choice_answers`、`question_media`、`published_question_media`、`release_baseline` 里对应 `question_id` 的行。图片文件不必删——`media/` 按 sha256 去重，可能被别的题共用。

### 6.5 其它失败

| 情况 | 处理 |
| --- | --- |
| 某题缺 `答案：` | 允许导入，`answer_latex` 留空，结果页标注「N 题缺答案」 |
| 某题缺 `解析：` | 允许导入，`solution_latex` 留空 |
| 某题 `type` 缺失或非法 | **整卷拒绝**（题型决定答案怎么存，不能默认） |
| 引用的图片文件不存在 | **整卷拒绝**，列出缺失路径 |
| 题号不连续 | 允许（源卷本来就缺题），结果页列出跳号位置 |

除 6.3 的两个明确分支外，失败一律整卷回滚，不做「部分导入了 12 题」这种状态——用户没法收拾。

### 6.6 分值缺失（几乎每卷都会遇到）

绝大多数高考/模拟卷把分值印在答题卡或卷首说明里，正文每个题号旁边是没有分值的。所以 `score` 全卷为空是常态，不是 skill 偷懒——`@q` 里少了 `score` 就说明卷面确实没有，**不许按题型猜一个填进去**（猜错会污染"卷面总分"和后续的得分统计）。

对应地，导入确认页要给一条兜底路：

- 按题型分组显示「本次导入共 15 题，其中单选题 7 题、多选题 3 题、实验题 2 题、计算题 3 题，分值均未识别」；
- 提供一个**可选的**批量填写入口：「单选 __ 分 / 多选 __ 分 / 实验 __ 分 / 计算 __ 分」，留空就不写；
- 用户不填也能正常导入，`max_score` 保持 `NULL`，之后在题库管理里还能改。

不要在导入器里硬编码"单选 4 分、多选 6 分"这类默认值——各省各年不一样，且这属于教学口径，不是技术默认值。

确认页同时支持**逐题填**（表格里每题一个输入框）。取值优先级：逐题填的 > tex 里的 `score` > 按题型填的默认值。

---

## 七、旧格式兼容

v1（当前线上已有的一批 tex）的正文是 `\noindent N. (题型) (YYYY-省卷-N) 题干`，题型在正文里、没有 `@q` 注释。导入器读 v1 文件时按下面的降级规则处理：

- 没有 `@paper` / `@year` / `@label` → 从 `\section*{}` 和 `(YYYY-省卷-N)` 反推；
- 没有 `@q` → 从正文第二个括号组取题型；
- 没有模块 → 留空，导入后在管理页批量补。

新产出一律写 v2（本文件）。v1 只读不写。

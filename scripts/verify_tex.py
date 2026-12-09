r"""按 `references/tex-import-contract.md` 校验成稿 tex。

检查项（任一不通过即 exit 1）：

1. 卷元数据 `% @paper` / `% @year` / `% @label` 齐备且格式正确；
2. 每道题上方有 `% @q N type=…`，`type` 在允许值里，`N` 与正文 `\\noindent N.` 一致；
3. 正文 `\\noindent N. (year-label-N)` 的括号内容与「文件头 + 题号」拼出来的完全一致；
4. `module` / `sub` 必须能在 `references/taxonomy-v2.md` 里逐字找到；
5. 图片引用（相对 tex 目录或绝对路径）必须真实存在；
6. 违禁命令与格式残留不存在（同旧版）；
7. 选择题的选项与答案自洽：选项从 A 起连续、`答案：` 的字母都在选项里、
   单选恰好 1 个字母、多选至少 2 个、字母升序不重复；
8. 核素符号 `${}_{Z}^{A}\mathrm{X}$` 的上下标方向：下标必须是该元素的原子序数、
   质量数必须大于电荷数、同一题内同一核素不能一处写 `${}_{y}^{82}` 另一处写 `${}_{82}^{y}`；
9. 模块名里的关键字必须真的在正文出现过（`磁场` 的题正文里找不到一个「磁」字就值得复核）；
10. `images/` 下不该有没被引用的图；
11. `\includegraphics` 只能出现在题干里：答案/解析段的图导入时会被静默丢掉；
12. 表格 `\begin{array}` 必须整块包在 `$…$` 里，单元格里的中文必须包 `\text{}`。

用法：
    python verify_tex.py <file.tex> [...]
    python verify_tex.py --allow-v1 <file.tex>     # 校验旧格式（无 @q 注释）时不报错

退出码 1 表示有文件不达标，可直接当作交付门禁。
"""
import argparse
import pathlib
import re

FORBIDDEN = [r"\hline", "itemize", r"\ce", r"\align", "tabular"]
LEFTOVER = [r"\vspace", r"\quad", r"\qquad", r"\_", r"\textbf"]

QUESTION_TYPES = {"单选题", "多选题", "填空题", "实验题", "计算题", "其他"}

# 相对路径（images/x.png）与绝对路径（D:/…/x.png，含裸盘符写法）都认。
IMG_REL_RE = re.compile(r"\\includegraphics(?:\[[^\]]*\])?\{([^}\\:]+?\.(?:png|jpg|jpeg|gif|svg))\}",
                        re.IGNORECASE)
IMG_ABS_RE = re.compile(r"\\includegraphics(?:\[[^\]]*\])?\{([A-Za-z]:[/\\][^}]+?\.(?:png|jpg|jpeg|gif|svg))\}",
                        re.IGNORECASE)

Q_RE = re.compile(r"^\\noindent\s*(\d+)\.\s*(.*)$", re.M)
Q_META_RE = re.compile(r"^%+\s*@q\s+(\d+)\s*(.*)$", re.M)
QTAG_RE = re.compile(r"^%+\s*@qtag\s+(\d+)\s*(.*)$", re.M)
KV_RE = re.compile(r"(\w+)=(\S*)")
OPT_RE = re.compile(r"^([A-Z])[.．]\s", re.M)
ANS_RE = re.compile(r"^答案：\s*(.*)$", re.M)

# 常见核素的原子序数。核素符号写反了（把电荷数写到上标）机器只能靠这张表发现，
# 所以只收高中物理会出现的元素；表里没有的符号（`X` 这种占位符、中子）只做一致性检查。
NUCLIDE_Z = {
    "H": 1, "He": 2, "Li": 3, "Be": 4, "B": 5, "C": 6, "N": 7, "O": 8, "F": 9, "Ne": 10,
    "Na": 11, "Mg": 12, "Al": 13, "Si": 14, "P": 15, "S": 16, "Cl": 17, "Ar": 18,
    "K": 19, "Ca": 20, "Ti": 22, "Cr": 24, "Mn": 25, "Fe": 26, "Co": 27, "Ni": 28,
    "Cu": 29, "Zn": 30, "Br": 35, "Kr": 36, "Rb": 37, "Sr": 38, "Ag": 47, "Cd": 48,
    "I": 53, "Xe": 54, "Cs": 55, "Ba": 56, "Au": 79, "Hg": 80, "Pb": 82, "Bi": 83,
    "Po": 84, "Rn": 86, "Ra": 88, "Th": 90, "Pa": 91, "U": 92, "Np": 93, "Pu": 94,
}

# `{}_{Z}^{A}\mathrm{X}` 与 `{}^{A}_{Z}\mathrm{X}` 两种写法都要认——
# 源码里的先后顺序不代表上下标角色，按 `_` / `^` 判断谁在下谁在上。
NUCLIDE_SUB_FIRST_RE = re.compile(
    r"\{\}_\{([^{}]*)\}\^\{([^{}]*)\}\s*(?:\\mathrm\{([A-Za-z]+)\}|([A-Z][a-z]?))")
NUCLIDE_SUP_FIRST_RE = re.compile(
    r"\{\}\^\{([^{}]*)\}_\{([^{}]*)\}\s*(?:\\mathrm\{([A-Za-z]+)\}|([A-Z][a-z]?))")

# 模块名 → 正文里至少该出现一个的关键字。用单词/单字而不是长短语，
# 是为了只在「完全对不上」时才提醒，避免天天误报。
MODULE_KEYWORDS = {
    "运动学": ["运动", "速度", "加速度"],
    "静力学": ["力", "平衡", "静止", "绳", "弹簧", "摩擦", "支持"],
    "动力学": ["力", "加速度", "牛顿", "质量"],
    "曲线运动": ["运动", "抛", "圆周"],
    "万有引力与航天": ["引力", "卫星", "行星", "轨道", "天体"],
    "功与机械能": ["功", "能"],
    "动量与力学综合": ["动量", "冲量", "碰撞"],
    "电荷与静电场": ["电"],
    "恒定电流": ["电"],
    "磁场": ["磁"],
    "电磁感应": ["磁", "感应"],
    "交变电流": ["交流", "变压", "电流", "电"],
    "几何光学": ["光"],
    "机械振动与机械波": ["波", "振动"],
    "近代物理（含波动光学）": ["光", "核", "衰变", "原子", "量子", "相对论"],
    "热学": ["热", "温", "气体", "分子"],
    "力学实验": ["实验"],
    "电学实验": ["实验"],
    "单位制与量纲": ["单位", "量纲"],
    "物理学史": ["物理", "发现", "提出"],
}

TAXONOMY_PATH = pathlib.Path(__file__).resolve().parent.parent / "references" / "taxonomy-v2.md"


def load_taxonomy(path: pathlib.Path):
    """从 taxonomy-v2.md 解析 (模块 -> {二级模块}) 白名单。解析不到就返回 (None, None)。"""
    if not path.exists():
        return None, None
    modules, subs = set(), set()
    in_table = False
    current = None
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if line.startswith("## 全表"):
            in_table = True
            continue
        if in_table and line.startswith("## "):
            break
        if not in_table:
            continue
        if line.startswith("### "):
            current = line[4:].strip()
            modules.add(current)
            continue
        match = re.match(r"^-\s+`([^`]+)`$", line)
        if match and current:
            subs.add(match.group(1))
    return modules or None, subs or None


def parse_kv(rest: str):
    """把 `type=单选题 score=4 module=X sub=Y topic=a b c` 拆成字典（topic 吃行末剩余）。"""
    values, cursor = {}, 0
    for match in KV_RE.finditer(rest):
        if match.start() != cursor and rest[cursor:match.start()].strip():
            break
        key = match.group(1)
        value = match.group(2)
        if key == "topic":
            tail = rest[match.start():].strip()
            values["topic"] = tail.split("=", 1)[1].strip() if "=" in tail else ""
            break
        values[key] = value
        cursor = match.end()
    return values


def nuclide_occurrences(text):
    """抓出 `{}_{Z}^{A}\\mathrm{X}` / `{}^{A}_{Z}\\mathrm{X}`，返回 [(符号, 下标, 上标)]。"""
    out = []
    for match in NUCLIDE_SUB_FIRST_RE.finditer(text):
        symbol = match.group(3) or match.group(4)
        out.append((symbol, match.group(1).strip(), match.group(2).strip()))
    for match in NUCLIDE_SUP_FIRST_RE.finditer(text):
        symbol = match.group(3) or match.group(4)
        out.append((symbol, match.group(2).strip(), match.group(1).strip()))
    return out


def check_nuclides(block: str, where: str, problems: list) -> None:
    """核素符号的上下标方向。这是 verify 唯一能抓「写反」的地方——纯文本里
    看不出对错，只能靠原子序数表和守恒关系反推。"""
    occurrences = nuclide_occurrences(block)
    if not occurrences:
        return
    seen = {}
    for symbol, sub, sup in occurrences:
        if symbol in NUCLIDE_Z and sub.isdigit() and int(sub) != NUCLIDE_Z[symbol]:
            problems.append(
                f"{where}：核素 {symbol} 的下标（电荷数）写成 {sub}，应为 {NUCLIDE_Z[symbol]}"
            )
        if sub.isdigit() and sup.isdigit() and int(sup) < int(sub):
            problems.append(
                f"{where}：核素 {symbol} 的质量数 {sup} 小于电荷数 {sub}，上下标写反了"
            )
        elif sub.isdigit() and sup.isdigit() and int(sup) == int(sub) and (symbol, sub) != ("H", "1"):
            problems.append(
                f"{where}：核素 {symbol} 的质量数等于电荷数（{sup}），上下标可疑"
            )
        seen.setdefault(symbol, set()).add((sub, sup))
    for symbol, pairs in seen.items():
        reported = set()
        for sub, sup in sorted(pairs):
            if sub == sup or (sup, sub) not in pairs:
                continue
            key = tuple(sorted(((sub, sup), (sup, sub))))
            if key in reported:
                continue
            reported.add(key)
            problems.append(
                f"{where}：核素 {symbol} 在本题内一处写 `{{}}_{{{sub}}}^{{{sup}}}`、"
                f"另一处写 `{{}}_{{{sup}}}^{{{sub}}}`，上下标角色不一致"
            )


def check_module_keywords(block: str, module: str, where: str, warnings: list) -> None:
    """模块名里的关键字至少要出现一次。只做弱提醒：判成「磁场」的题正文里
    连一个「磁」字都没有，通常不是漏字就是模块判错了（示波管被当成显像管之类）。"""
    keywords = MODULE_KEYWORDS.get(module or "")
    if not keywords:
        return
    if any(keyword in block for keyword in keywords):
        return
    warnings.append(
        f"{where}：判成 `{module}`，但正文里找不到 {'/'.join(keywords)} 任何一处，请复核模块"
    )


def check_unused_images(base: pathlib.Path, rel_refs, warnings: list) -> None:
    """images/ 里没被引用的图。裁错了、换代了都会留下孤儿文件，一条条进包只是白占体积。"""
    image_dir = base / "images"
    if not image_dir.is_dir():
        return
    suffix_ok = {".png", ".jpg", ".jpeg", ".gif", ".svg", ".webp"}
    referenced = {
        pathlib.PurePosixPath(str(ref).replace("\\", "/")).name for ref in rel_refs
    }
    unused = sorted(
        item.name
        for item in image_dir.iterdir()
        if item.is_file() and item.suffix.lower() in suffix_ok and item.name not in referenced
    )
    if unused:
        head = "、".join(unused[:5]) + ("…" if len(unused) > 5 else "")
        warnings.append(f"images/ 里有 {len(unused)} 张没被引用的图：{head}")


CJK_RE = re.compile(r"[\u3000-\u303f\u3400-\u4dbf\u4e00-\u9fff\uff00-\uffef]+")


def _inside_math(text: str, pos: int) -> bool:
    """`pos` 之前有没有未闭合的 `$`（含 `$$`）或 `\\[`。"""
    dollars = 0
    brackets = 0
    cursor = 0
    while cursor < pos:
        ch = text[cursor]
        if ch == "\\":
            nxt = text[cursor + 1] if cursor + 1 < len(text) else ""
            if nxt == "[":
                brackets += 1
            elif nxt == "]":
                brackets = max(0, brackets - 1)
            cursor += 2  # `\\\\`（array 行分隔）也一起跳过
            continue
        if ch == "$":
            if text.startswith("$$", cursor):
                dollars += 1
                cursor += 2
                continue
            dollars += 1
        cursor += 1
    return dollars % 2 == 1 or brackets > 0


def check_arrays(text: str, problems: list) -> None:
    """表格必须整块包在 `$…$` 里，中文单元格必须包 `\\text{}`。

    软件里的正文渲染只认 `$…$`：裸 `\\begin{array}` 会被拆成「一个公式命令 + 一堆正文」，
    卷面上就是红色的 `\\begin{array}{c|c}` 和 `&460W`。中文直接写在数学模式里，
    KaTeX 也会报错——所以这两条都是硬伤，不是风格问题。
    """
    for match in re.finditer(r"\\begin\{array\}", text):
        start = match.start()
        end_match = re.search(r"\\end\{array\}", text[start:])
        if not end_match:
            problems.append("有 `\\begin{array}` 却没有配对的 `\\end{array}`")
            continue
        block = text[start:start + end_match.end()]
        if not _inside_math(text, start):
            problems.append(
                "表格 `\\begin{array}` 没包在 `$…$` 里——软件会把公式区和正文切碎，"
                "请整块写成 `$\\begin{array}…\\end{array}$`"
            )
        for run in CJK_RE.finditer(block):
            if block[:run.start()].rstrip().endswith("\\text{"):
                continue
            problems.append(
                f"表格里的中文没包 `\\text{{}}`：…{run.group(0)}… —— 数学模式直接吃汉字会渲染报错"
            )
            break


def check(path: pathlib.Path, allow_v1: bool, modules, subs) -> bool:
    text = path.read_text(encoding="utf-8")
    problems = []
    warnings = []

    # ---- 1. 卷元数据 ----
    head = "\n".join(text.splitlines()[:40])
    paper = re.search(r"^%+\s*@paper\s+(.+)$", head, re.M)
    year = re.search(r"^%+\s*@year\s+(\d{4})$", head, re.M)
    label = re.search(r"^%+\s*@label\s+(\S+)$", head, re.M)

    if not allow_v1:
        if not paper:
            problems.append("缺少 `% @paper <试卷标题>`")
        if not year:
            problems.append("缺少或非法 `% @year <四位年份>`")
        if not label:
            problems.append("缺少或非法 `% @label <卷别标签>`（不能含空格和斜杠）")

    year_value = year.group(1) if year else None
    label_value = label.group(1) if label else None

    # ---- 2/3/4. 每题 ----
    q_meta = {}
    for match in Q_META_RE.finditer(text):
        q_meta[int(match.group(1))] = parse_kv(match.group(2))

    q_extra = {}
    for match in QTAG_RE.finditer(text):
        q_extra.setdefault(int(match.group(1)), []).append(parse_kv(match.group(2)))

    questions = Q_RE.findall(text)
    numbers = []

    # 切出每题完整正文（本题首行到下一题首行之前），供选项/答案自洽检查
    blocks = {}
    matches = list(Q_RE.finditer(text))
    for index, match in enumerate(matches):
        end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
        block = text[match.start():end]
        # 切到本题尾部会带上下题的 `% @q … module=…` 注释行，不去掉的话
        # 「本题正文里有没有磁字」这种检查会被下一题的标签带偏。
        block = re.split(r"\n%+\s*@q\s", block)[0]
        blocks[int(match.group(1))] = block

    for number_text, body in questions:
        number = int(number_text)
        numbers.append(number)
        where = f"第 {number} 题"

        meta = q_meta.get(number)
        if meta is None and not allow_v1:
            problems.append(f"{where}：上方缺少 `% @q {number} type=…` 元数据行")
        if meta is not None:
            qtype = meta.get("type")
            if not qtype:
                problems.append(f"{where}：`@q` 行缺 `type`")
            elif qtype not in QUESTION_TYPES:
                problems.append(f"{where}：`type={qtype}` 不在允许值 {'/'.join(sorted(QUESTION_TYPES))} 内")

            score = meta.get("score")
            if score is not None:
                if not score.isdigit() or int(score) <= 0:
                    problems.append(f"{where}：`score={score}` 必须是正整数")

            module = meta.get("module")
            sub = meta.get("sub")
            if module and modules and module not in modules:
                problems.append(f"{where}：`module={module}` 不在 taxonomy-v2 的模块名里")
            if sub and subs and sub not in subs:
                problems.append(f"{where}：`sub={sub}` 不在 taxonomy-v2 的二级模块名里")
            if sub and not module:
                problems.append(f"{where}：写了 `sub` 却没写 `module`")

        for extra in q_extra.get(number, []):
            module = extra.get("module")
            sub = extra.get("sub")
            if module and modules and module not in modules:
                problems.append(f"{where}：`@qtag module={module}` 不在 taxonomy-v2 的模块名里")
            if sub and subs and sub not in subs:
                problems.append(f"{where}：`@qtag sub={sub}` 不在 taxonomy-v2 的二级模块名里")

        # 正文 id 与文件头一致性
        body_match = re.match(r"^\(([^)]+)\)\s*", body)
        if not body_match:
            problems.append(f"{where}：正文没有以 `(year-label-N)` 开头")
        elif year_value and label_value:
            expected = f"{year_value}-{label_value}-{number}"
            actual = body_match.group(1).strip()
            if actual != expected:
                problems.append(f"{where}：正文 id 是 `{actual}`，应为 `{expected}`")

    if not numbers:
        problems.append("没有找到任何 `\\noindent N.` 题目")

    # ---- 7. 选择题：选项连续 + 答案字母自洽 ----
    for number, block in blocks.items():
        meta = q_meta.get(number) or {}
        qtype = meta.get("type")
        if qtype not in ("单选题", "多选题"):
            continue
        where = f"第 {number} 题"
        labels = OPT_RE.findall(block)
        if labels:
            expected = [chr(ord("A") + i) for i in range(len(labels))]
            if labels != expected:
                problems.append(f"{where}：选项标签 {labels} 不是从 A 起的连续序列")
        answer = ANS_RE.search(block)
        if not answer:
            problems.append(f"{where}：选择题没有 `答案：` 行")
            continue
        raw = answer.group(1).strip()
        letters = re.sub(r"[^A-Z]", "", raw)
        if not letters:
            problems.append(f"{where}：`答案：{raw}` 不是字母选项")
            continue
        if list(letters) != sorted(set(letters)):
            problems.append(f"{where}：`答案：{raw}` 字母应升序且不重复")
        if labels and any(ch not in labels for ch in letters):
            problems.append(f"{where}：`答案：{raw}` 含选项里没有的字母（选项 {labels}）")
        if qtype == "单选题" and len(set(letters)) != 1:
            problems.append(f"{where}：`type=单选题` 但答案有 {len(set(letters))} 个字母")
        if qtype == "多选题" and len(set(letters)) < 2:
            problems.append(f"{where}：`type=多选题` 但答案只有 1 个字母")

    # ---- 8/9. 核素上下标 + 模块关键字 ----
    for number, block in blocks.items():
        meta = q_meta.get(number) or {}
        where = f"第 {number} 题"
        check_nuclides(block, where, problems)
        check_module_keywords(block, meta.get("module", ""), where, warnings)

    # ---- 5. 图片 ----
    base = path.parent
    rel_refs = IMG_REL_RE.findall(text)
    abs_refs = IMG_ABS_RE.findall(text)
    missing = [ref for ref in rel_refs if not (base / ref).exists()]
    missing += [ref for ref in abs_refs if not pathlib.Path(ref).exists()]
    if missing:
        problems.append(f"图片不存在：{missing}")
    check_unused_images(base, rel_refs, warnings)

    # ---- 11. 图片必须在题干里 ----
    # 导入器（Rust 侧 build_package）只收题干里的图：答案段落里的
    # `\includegraphics` 会被静默丢掉，考生看到「见下图」却没有图。
    for number, block in blocks.items():
        answer_at = block.find("答案：")
        if answer_at < 0:
            continue
        tail = block[answer_at:]
        for ref in IMG_REL_RE.findall(tail) + IMG_ABS_RE.findall(tail):
            problems.append(
                f"第 {number} 题：`\\includegraphics` 出现在答案/解析段（{ref}）——"
                "导入只收题干里的图，这张会丢；把结论写进文字，或把图挪到题干"
            )

    # ---- 6. 违禁 / 残留 ----
    check_arrays(text, problems)
    for bad in FORBIDDEN:
        if bad in text:
            problems.append(f"出现禁用命令/环境：{bad}")
    for bad in LEFTOVER:
        count = text.count(bad)
        if count:
            problems.append(f"出现应清除的残留：{bad} ×{count}")

    # ---- 输出 ----
    print(f"[{path.name}] refs={len(rel_refs) + len(abs_refs)} missing={missing} questions={numbers}")
    for item in warnings:
        print("  WARN:", item)
    if problems:
        for item in problems:
            print("  FAIL:", item)
        return False
    print("  OK")
    return True


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("tex", nargs="+")
    ap.add_argument("--allow-v1", action="store_true",
                    help="接受没有 @paper/@year/@label 与 @q 注释的旧格式文件")
    ap.add_argument("--taxonomy", default=str(TAXONOMY_PATH),
                    help="taxonomy-v2.md 路径，用于校验模块名")
    args = ap.parse_args()

    modules, subs = load_taxonomy(pathlib.Path(args.taxonomy))

    all_ok = True
    for name in args.tex:
        all_ok &= check(pathlib.Path(name), args.allow_v1, modules, subs)

    if not all_ok:
        raise SystemExit(1)


if __name__ == "__main__":
    main()

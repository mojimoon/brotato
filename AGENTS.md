# AGENTS.md — Brotato Codex

## 项目概述

基于反编译游戏数据构建的 Brotato 网页图鉴（13 种语言）。仓库位于反编译游戏根目录下的 `codex/` 子目录中。

**关键前提**：数据管线需要 GDRE 反编译的 **1.2** 游戏工程。`BASE_DIR` 依次取：环境变量 `BROTATO_GAME` → `codex/..`（若其中有 `project.godot`）→ `codex/../1.2.0.6`（1.2.0.6 正式版）。

## 技术栈

- **数据管线**：Python 3 — 解析 Godot `.tres` 文件，渲染效果文本，生成 `public/data/brotato_data.<lang>.json` + `languages.json` + `public/icons/`
- **前端**：Vue 3 + Element Plus + Vite（另用 chart.js / vue-chartjs），包管理用 pnpm
- **翻译工具**：`translations/` 下是独立的 Vite 应用（端口 5174）

## 常用命令

```bash
# 翻译分析（需反编译数据）
cd translations && python analyze.py

# 翻译修正工具（独立 Vite 应用，端口 5174）
cd translations && pnpm install && pnpm dev

# 前端 UI 文案（修改后需重新运行 main.py 才会写入数据 JSON）
python build_ui_strings.py   # 生成 ui_strings.json

# 数据管线
python main.py

# 主应用开发
pnpm install && pnpm dev    # 端口 3000
pnpm build                  # 输出到 dist/
```

## 两个 Vite 应用

| 应用 | 目录 | 端口 | 用途 |
|------|------|------|------|
| 主图鉴 | 根目录 | 3000 | 按当前语言读取 `public/data/brotato_data.<lang>.json` 渲染 |
| 翻译工具 | `translations/` | 5174 | 手动匹配缺失翻译键，导出 `translations_merged.json` |

两个应用独立 `pnpm install`，互不依赖。

## 数据流

```
GDRE 反编译数据 (.tres, .csv)
  ↓ python translations/analyze.py
translations/merged_analysis.json  (缺失翻译键分析)
  ↓ 网页工具手动匹配
public/data/translations_merged.json  (翻译修正)
  ↓                                   build_ui_strings.py → ui_strings.json (前端文案)
  ↓ python main.py  ←────────────────────────────────┘
public/data/brotato_data.<lang>.json ×13 + languages.json + public/icons/
  ↓ Vue 前端按语言 fetch
浏览器渲染
```

## Python 脚本注意事项

### main.py（~3900 行）

- `BASE_DIR`：见上文；翻译来自单一的 `resources/translations/translations.csv`（含 DLC）
- 内容清单来自物品套组 `updates/item_sets/*.tres`（`ITEM_SETS`，顺序 = 游戏内顺序），每条记录带 `set`（`base` / `new_dawn` / `paws_n_claws` / `abyssal_terrors` / `primal_dread`）；DLC2 的 `meca_items` / `mutant_items` / `evolution_items` 额外带 `evolution`（`meca` / `mutant` / `both`）。角色保持套组顺序，武器 / 道具按 tier + 英文名排序
- `.tres` 的内联 `SubResource`（1.2 的 custom_args）由 `parse_tres_file()` 解析到 `sub_resources`
- `KEYS_NEEDING_OPERATOR` / `KEYS_NEEDING_PERCENT` 启动时与游戏 `singletons/text.gd` 的同名表取并集
- 1.2 新增效果脚本的参数在 `_dlc2_effect_args()` 中按各脚本 `get_args()` 复刻（以 `eff['script']` 区分）
- 诅咒：`_build_curse_types()` 开头是 1.2 / DLC2 规则（照 `dlc_1_data.gd curse_item()`，NullEffect 子类只提高 `value`）；`scaling_cursed()` 为 False 的效果在 `<scaling>` 上加 `fixed="1"`，前端诅咒时不放大（燃烧、生成冷却型建筑、光剑反弹等）
- 关联内容 `related`（`add_related()`）：道具按 `replaced_by` 链（沙漏、金鱼、魔镜、扫描仪、恐龙蛋→弹药恐龙）；角色按初始道具 / 武器效果。角色 `starting_items` 是武器选择界面里可选的初始道具（驯兽师）。前端 `RelatedSection.vue`
- 角色禁用道具 `banned`：`banned_item_groups` 按游戏 `singletons/item_service.gd` 的 `item_groups` 展开（`load_item_groups()`）+ `banned_items`，去重；只影响商店道具池，无尽波次不生效。前端 `CharacterDetail.vue` 复用 `RelatedSection`
- 道具 `mut_limit`（`item_mutation_limit()`，复刻 `can_effect_be_copied_by_mutation()` 遍历全部效果）：`no_copy` 无法复制 / `min_evo` 全部候选需异变≥58 / `cap` 达到运行时上限（概率 100%、敌人速度 −75%、水母盾 3 个等，`caps` 带值）后不再复制。`dlc_2_data.gd` 的 `Keys.X_hash` 经 `KEY_STRINGS`（`singletons/keys.gd`）转成键字符串（`stat_jellyshield_count` → `jellyshield_count`）。前端：筛选「异变限制」、详情标签、网格左下角 × / ≥
- 道具 `can_be_looted = false` 或 `max_nb = 0` 不进商店，`value` 置 0；`fossil` 标记按 `item_fossil_` 前缀
- 游戏版本号从 `singletons/progress_data.gd` 的 `VERSION` 读取，写入 `meta.game_version`（页头显示）
- 语言列表 `LANGS`（13 种）在 `main.py` 与 `build_ui_strings.py` 中各有一份，**顺序必须一致**；`LANG_META` 输出为 `languages.json`
- 先构建含全部语言的数据，再由 `prune_data_for_lang()` 裁剪为每语言一份 JSON，并把 `ui_strings.json` 中对应语言的文案注入为 `ui` 字段
- 冷却时间：`spawn_cooldown` 已是秒，**不要**除以 60；`structure_stats.cooldown` 和 `weapon_stats.cooldown` 是帧数，需除以 60
- 效果渲染只走 `render_effect_text()`；`_build_effect_args_and_signs()` 是未被调用的旧代码，不要在其上修改
- `text_key = "[EMPTY]"` 的效果会被过滤
- `stat_scaled = "different_item"` 映射为 `tr("ITEM")` 而非 `tr("DIFFERENT_ITEM")`
- 废案武器排除在 `EXCLUDED_WEAPONS` 中（如 `weapon_knuckles`）
- 输出时 `separators=(',', ':')` 生成紧凑 JSON
- 无法渲染的效果写入 `public/data/unrenderable_effects.md`

### update_history.py（更新历史）

- 1.2.0.0 起的平衡性更新：`ENTRY_HISTORY`（武器 / 道具 / 角色详情页底部，武器按 family id）+ `MECH_HISTORY`（资源页「机制更新历史」，可折叠）。来源是官方更新日志（`../other_mods/update_log.txt`），与游戏文件不符时以文件为准；敌人改动、bug 修复不收录；1.2.0.2、1.2.0.4 的各 beta 合并为一个版本。整理并勘误后的官方日志在 `docs/official-patch-notes-1.2.md`，新版本先更新该文件
- 操作：`snap`（对比本仓库 git tag 的数据快照，`cur` = 当前构建；效果文本数字不变的视为改写，忽略）、`eff`（当前效果 + 旧值覆盖重新渲染）、`add_eff` / `del_eff` / `start` / `ban` / `no_upgrade` / `start_for` / `new` / `note`
- 自由文本 `N(...)` 必须写满 13 种语言；`{@KEY}` 替换为游戏翻译（物品 / 角色名等）
- 每行带调整性质 `nat`：buff 增强 / nerf 削弱 / rework 重做 / fix 修复（修复意料外行为，如角色禁用无用道具）。与「新增 / 移除」无关：新增负面效果 = 削弱。数值行按游戏配色（绿 = 有利）和数值方向自动判断，判断不了或方向相反（如“击杀 N 个敌人”越少越好）时在操作末尾加 `{'nat': ...}` 或逐行 `{'nats': [..., None = 自动]}`；`N(nat=..., ...)` 给注释行定性。移除初始武器默认为修复。条目中未定性的行在 main.py 输出中警告；`MECH_HISTORY` 可不定性（新功能、1.2.0.0 初期性能）
- `MECH_HISTORY` 只写通用机制；只涉及某个角色 / 道具的规则（如异变不能复制某效果）写在该条目的 `ENTRY_HISTORY` 里
- 增量构建：已冻结版本的历史（13 种语言渲染结果）存在 `history_frozen.json`，构建时直接读取、跳过这些版本的定义，只计算新版本，平时构建不需要 git 快照。新版本流程：先在旧数据上运行 `python main.py --freeze-history`（重新计算并冻结当前定义的全部版本），再换新游戏文件，新版本条目用 `snap` 对比上一版本 tag 与 `cur`。已冻结版本若要补条目，需重新 `--freeze-history`（此时旧版本的 `snap` 仍需对应 tag 存在）；前端渲染在 `historyLineHtml()`，组件 `HistorySection` / `HistoryList`

### build_ui_strings.py

- 所有前端 UI 文案（tab、筛选、资源页 sections、标签翻译等）在此用 `T(...)` 按 `LANGS` 顺序写 13 个值，生成 `ui_strings.json`
- 新增前端文案：在这里加键 → 运行脚本 → 运行 `main.py` → 前端用 `S.<key>` 访问

### translations/analyze.py

- `PROJECT_ROOT = SCRIPT_DIR.parent.parent` — 同样依赖反编译目录结构
- 扫描 `*effect*.tres` 文件，与 CSV 交叉比对找出缺失翻译键

## 前端约定

### 结构

- `src/App.vue`：仅为外壳（头部、Tab、筛选栏、主内容/资源页切换），`onMounted(initCodex)`
- `src/store/codexStore.js`：**所有共享状态、计算属性、渲染函数和数据加载**都在这里，以模块级 `ref`/`computed` 导出；组件直接 import 使用，不用 props/emit 传递全局状态，也不用 Pinia
- `src/components/`：
  - 布局：`AppHeader`、`FilterBar`、`MainContent`（`ItemGrid` + `DetailPanel`）、`ResourcesPanel`
  - 网格：`ItemGrid` → `GridCard`
  - 详情：`DetailPanel` 按 Tab 分派到 `WeaponDetail` / `ItemDetail` / `CharacterDetail`，共用 `DetailHeader`、`TierTabs`、`EffectsList`、`WeaponStatRows`、`PriceSection`、`CurseSection`、`TagBadge`、`AttackSpeedCalculator`
- `src/styles/theme.css`（主题变量、Element Plus 覆盖）+ `src/styles/app.css`（布局），在 `main.js` 全局引入；组件内只放 scoped 局部样式

### 数据与多语言

- `BASE`（`codexStore.js` 顶部）：生产环境从 jsDelivr 镜像 CDN 加载 `public/` 数据，**URL 中带版本 tag（如 `@v2.0.2`），发版时需同步更新**；开发环境用 `BASE_URL`
- 切换语言时 `watch(currentLang)` 重新 fetch `brotato_data.<lang>.json`；`languages.json` 提供下拉菜单列表；默认语言由浏览器 locale 推断
- UI 文案统一通过 `S`（= `rawData.ui`）访问，不要在组件里硬编码文本
- 用户偏好（语言、主题、排序等）以 `brotato_*` 键存 `localStorage`

### UI 细节

- 主题切换通过 `isDark` ref + `watch` 给 `<html>` 和 `<body>` 添加 `light-theme` class
- `html` 和 `body` 必须设置相同背景色，防止宽屏下两侧露出不同底色
- Tab 图标：武器=Aim，道具=Box，角色=User，资源=Collection（`@element-plus/icons-vue`）
- 语言切换：`AppHeader` 中的 el-dropdown，按钮内直接显示当前语言名，不用 `:icon` prop
- 效果行使用两个 flex 子元素（`eff-prefix` + `eff-text`）避免换行
- `<icon>short_key</icon>` 语法由 Python 端生成，前端 `renderEffectText()` 替换为 `<img>` 渲染
- 属性图标前缀（`renderEffectPrefix()`）：效果带 `icon` 字段且能在 `stat_icons` 中解析时显示对应 stat icon；否则显示 `·` 以保持对齐
- 左侧网格：`repeat(auto-fill, minmax(85px, 1fr))` 布局
- 右侧详情面板：独立滚动
- 武器按 family 分组（去掉尾部 `_数字` 后缀合并同族武器），详情面板显示 T1-T4 切换
- 物品套组：列表角标用缩写（ND / PC / DLC1 / DLC2，本体无角标；DLC2 机械 / 异变道具用 MECA / MUT / EVO 覆盖），详情页显示游戏内全名（`ITEM_SET_*`，本体用 `S.baseGame`）
- 武器详情：诅咒与机械化（`mecaStats()`，复刻 `DLC2Data._boost_evolved_weapon_stats`，强度 1–20）互斥；角色无诅咒预览
- 冷却：1.2 换弹 = max(普通冷却, 攻速作用于 round(基础冷却 × 倍率))（`getReloadFrames()`）；`attack_duration > 0` 的近战武器（鞭子、连枷等）为动画驱动，提示冷却 = 冷却 + 动画时长

## CI/CD

`.github/workflows/deploy.yml`：push 到 `main` 时自动构建并部署到 GitHub Pages（数据文件在生产环境走 CDN，见上文 `BASE`）。

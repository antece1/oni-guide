# 缺氧进阶学习手册（Oxygen Not Included Advanced Guide）

English (default): https://antece1.github.io/oni-guide/ · 中文：https://antece1.github.io/oni-guide/zh/

给已经会前期的玩家：从「电解制氧 + 穿气压服下去采石油」开始，一路学到后期主动冷却、太空、核能和巨型殖民地。

- **中英双语**：默认英文，每页右上角的按钮切换到另一种语言的同一页
- **游戏版本**：U60-763796（2026-11-19，2026 年 11 月生活质量更新），全 DLC：眼冒金星！、寒霜行星包、仿生增幅包、史前行星包、水生行星包
- **内容**：37 章（四个阶段 + DLC 专章 + 附录）、8 个交互计算器、5 张数据表（452 个建筑、元素物性、喷口、食物、中英名称对照）
- 每章结构：一句话 → 原理要点 → 网格示意图 → 算一遍 → 在游戏里动手 → 常见翻车 → 自测
- 没有使用任何游戏截图；示意图都是按格子手画的 SVG

## 目录结构

| 路径 | 内容 |
|---|---|
| `docs/` | 生成好的网站（GitHub Pages 直接发布这个目录）：根目录是英文，`docs/zh/` 是中文 |
| `src/chapters/` | 中文章节源文件（HTML 片段 + 头信息） |
| `src/en/` | 英文：`chapters/`（同名文件）、`index.html`、`calc.json`（计算器文字对照） |
| `src/assets/` | 样式、导航搜索脚本 `app.js`、计算器 `calc.js` |
| `data/` | 从 Wiki 数据模块提取的精简游戏数据（网站和章节记号都用它） |
| `build.py` | 把 `src/` + `data/` 拼成 `docs/`（只用 Python 标准库） |
| `tools/` | 数据提取与查询脚本 |

## 本地预览

```bash
python3 build.py
python3 -m http.server 8791 --directory docs
```

然后浏览器打开 http://localhost:8791 。（直接双击 `docs/index.html` 也能看，但搜索和计算器的元素列表要通过服务器才能读到数据。）

## 写章节用的记号

章节里写 `{{b:Electrolyzer}}` 会被换成建筑的官方中文名（悬停显示英文名和关键数据，点击跳到数据表）；`{{e:ID}}` 是元素，`{{n:ID}}` 是小动物/植物/物品/喷口等；`[[s1-2]]` 链接到别的章节；`<card b="ID"></card>` 生成建筑数据卡；`<bp>…</bp>` 是网格示意图；`<calc type="…"></calc>` 是计算器。完整说明见 `build.py` 开头。

改了中文章节要同步改 `src/en/chapters/` 里的同名文件。检查记号：`python3 build.py --check [zh|en] [章节id]`（不带参数查两种语言；还会检查示意图里写了全名的建筑尺寸是否和游戏数据一致）。

## 数据来源与许可

- 建筑、元素、小动物、植物、喷口、食物、科技的数值和游戏内官方简体中文名，来自 [Oxygen Not Included Wiki](https://oxygennotincluded.wiki.gg/) 的数据模块（`Module:Data/*`、`Module:I18n/*`）和机制页面。Wiki 内容采用 **CC BY-SA 4.0** 许可，`data/` 目录下的数据同样按 CC BY-SA 4.0 提供。
- 版本改动来自 Klei 官方更新说明。
- Oxygen Not Included 是 Klei Entertainment 的商标。本项目是个人学习笔记，与 Klei 无关。
- 发现数字和游戏里不一致，以游戏为准（版本可能又更新了），欢迎提 issue。

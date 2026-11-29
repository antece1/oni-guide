# tools/ 用法（写章节时查数据）

所有数据来自缺氧 Wiki（oxygennotincluded.wiki.gg）的数据模块与页面，CC BY-SA 4.0。

- `python3 -I tools/extract.py` —— raw/*.json.gz → data/*.json（网站用的精简数据）
- 查建筑/元素（需要先把 raw 解成 db 目录，或者直接用 data/*.json）：
  `python3 -I -c "import json;b=json.load(open('data/buildings.json'));print(b['Electrolyzer'])"`
- 读 Wiki 页面原文（英文 wikitext，已清理链接）：
  `python3 -I tools/wp.py <(gunzip -c raw/wiki_en_pages.json.gz) list`
  `python3 -I tools/wp.py <(gunzip -c raw/wiki_en_pages.json.gz) show "Bionic Duplicant" 8000`
  `python3 -I tools/wp.py <(gunzip -c raw/wiki_en_pages.json.gz) grep "正则"`
- 建筑页的信息框原文：raw/wiki_building_pages.json.gz（同样可用 wp.py）
- 小动物/植物/食物/装备原始数据：raw/Data__Critters.json.gz 等（gzip JSON）
- 中英官方名：data/names.json（id → [简中, 英文, 类型]），strings 全量在 raw/strings_zh_en.json.gz
- 章节写完先 `python3 -I build.py --check <章节id>` 检查记号，再 `python3 -I build.py` 生成 docs/

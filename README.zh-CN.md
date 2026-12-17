<div align="center">

<img src="docs/assets/logo.svg" width="96" alt="OpenBioIndex logo">

<h1>OpenBioIndex</h1>

<p><b>每周更新的全球多平台开源生物软件图谱</b><br>
12 大平台 · 29 条发现渠道 · 14 个生物学科 · 74 个子方向 · 中英双语检索</p>

<p><a href="README.md">English</a> · <b>简体中文</b></p>

</div>

> **第一次完整抓取尚未完成。** 本页是占位说明。首次抓取通过校验后，每周同步流程会用完整生成的 README（目录数字、学科表格、图表与方法论）替换它。

## 这是什么

OpenBioIndex 收录开源的生物学、生物信息学与计算生物学工具：既来自 GitHub，也来自生物软件真正分布的地方，包括 Bioconductor 与 CRAN、bio.tools、Galaxy ToolShed、nf-core 与 WorkflowHub、Bioconda、PyPI、Spack 与 Debian Med、GitLab 与科研机构代码托管、SourceForge、实验室网站、Zenodo、Hugging Face，以及 Europe PMC 收录的软件论文。

每条记录都跨平台去重，归入 14 个生物学科、74 个子方向，配有中英双语简介，并按公开的公式排序。bio.tools 与期刊来源显示的是引用数，而不是星标数。

## 目录结构

- `scripts/`：各平台爬虫、跨平台合并、校验关卡、图表与文档生成
- `data/`：发现渠道配置、人工整理的种子与中文简介分片
- `src/`：React + Vite 网页图谱
- `docs/templates/`：由实时目录渲染的 README 与方法论模板

姊妹项目：[OpenChemIndex](https://github.com/FelixJiashengFu/open-chem-index) · [OpenPhysIndex](https://github.com/FelixJiashengFu/open-phys-index)。

许可证：[MIT](LICENSE)。

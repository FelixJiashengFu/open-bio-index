import type { LoadedCatalog } from './loadCatalog';
import type { RepoRecord } from '../types/catalog';

export interface BilingualDesc {
  zh: string;
  en: string;
  hasCuratedZh: boolean;
  originalIsZh: boolean;
}

const CJK_RE = /[\u4e00-\u9fff]/;

// Biology technical glossary ordered roughly by specificity for clean Chinese phrase enrichment
const BIO_GLOSSARY: [RegExp, string][] = [
  [/\bsingle[- ]cell|\bscrna|\bsnrna|\bscanpy\b|\bseurat\b|\banndata\b/i, '单细胞组学分析'],
  [/\bspatial transcriptom|\bspatial omics|\bvisium\b|\bmerfish|\bxenium|\bstereo-seq/i, '空间转录组学'],
  [/\brna-?seq\b|\btranscriptom|\bdifferential expression|\bdeseq|\bedger\b|\bisoform/i, '转录组与差异表达分析'],
  [/\bchip-?seq|\batac-?seq|\bchromatin|\bepigenom|\bmethylation|\bhi-?c\b|\benhancer/i, '表观基因组与染色质分析'],
  [/\bvariant call|\bsnp\b|\bindel|\bvcf\b|\bgatk\b|\bgermline|\bsomatic/i, '变异检测与基因分型'],
  [/\bgenome assembl|\bde novo assembl|\bassembler\b|\bscaffold|\bcontig|\bhifi\b|\bnanopore/i, '基因组组装与长读长测序'],
  [/\bread alignment|\baligner\b|\bmapping reads|\bbam\b|\bsam\b|\bminimap|\bbwa\b|\bbowtie/i, '测序读段比对与 BAM 处理'],
  [/\bannotation|\bgene prediction|\bortholog|\bhomolog|\bpangenome/i, '基因组注释与同源分析'],
  [/\bgwas\b|\bpolygenic|\bfine-?mapping|\bheritability|\bmendelian randomi/i, '全基因组关联与统计遗传'],
  [/\bcancer|\btumou?r|\boncolog|\bclinical genom|\bpharmacogenom/i, '肿瘤与临床基因组学'],
  [/\bepidemiolog|\boutbreak|\binfectious|\btransmission model|\bsurveillance/i, '传染病流行病学建模'],
  [/\bphylogen|\bphylogeny|\btree inference|\bmaximum likelihood tree|\bbayesian phylo/i, '系统发育推断'],
  [/\bpopulation genetic|\bcoalescent|\bselection scan|\bdemograph|\bancestry/i, '群体遗传与进化分析'],
  [/\bmetagenom|\bmicrobiom|\b16s\b|\bamplicon|\btaxonomic profil|\bmetatranscriptom/i, '宏基因组与微生物组分析'],
  [/\bvir(al|us|ome)\b|\bphage\b|\bsars-cov|\bhiv\b|\binfluenza/i, '病毒基因组学'],
  [/\becolog|\bbiodiversit|\bspecies distribution|\bcamera trap|\bbioacoustic|\banimal movement/i, '生态学与生物多样性分析'],
  [/\bprotein structure|\balphafold|\bfolding|\bprotein design|\bcryo-?em|\bcrystallograph/i, '蛋白质结构预测与设计'],
  [/\bmolecular dynamics|\bmd simulation|\bgromacs|\bopenmm|\bamber\b|\bnamd\b/i, '生物分子动力学模拟'],
  [/\bdocking|\bvirtual screening|\bbinding affinity|\bligand/i, '分子对接与结合预测'],
  [/\bproteomic|\bmass spectrometr|\bpeptide|\bdia\b|\blc-?ms/i, '质谱蛋白质组学'],
  [/\bmetabolomic|\blipidomic|\bmetabolite/i, '代谢组学分析'],
  [/\bmetabolic model|\bflux balance|\bsbml\b|\bcobra\b|\bgene regulatory network|\bpathway/i, '代谢网络与系统生物学建模'],
  [/\bsynthetic biology|\bgenetic circuit|\bdna design|\bcrispr|\bguide rna|\bsgrna/i, '合成生物学与基因编辑设计'],
  [/\bmicroscop|\bsegmentation|\bcell tracking|\bfluorescen|\bbioimage|\bwhole slide|\bpatholog/i, '生物图像分析与显微成像'],
  [/\bmri\b|\bfmri\b|\beeg\b|\bmeg\b|\bneuroimag|\bconnectom|\bspike sorting|\belectrophysiolog/i, '神经影像与电生理分析'],
  [/\bpose estimation|\bbehavio(u)?r|\banimal tracking/i, '动物行为与姿态分析'],
  [/\bprotein language model|\bfoundation model|\besm\b|\bdna language model|\bgenomic language/i, '生物基础模型与序列语言模型'],
  [/\bdeep learning|\bneural network|\bmachine learning|\btransformer/i, '生物数据机器学习'],
  [/\bworkflow|\bpipeline|\bnextflow|\bsnakemake|\bgalaxy\b|\bcwl\b|\bwdl\b/i, '可复现分析工作流'],
  [/\bfasta\b|\bfastq\b|\bgff\b|\bbed\b|\bfile format|\bparser\b/i, '生物数据格式解析'],
  [/\bgenome browser|\bvisuali[sz]|\bplot|\bheatmap|\bcircos/i, '组学数据可视化'],
  [/\bsequence alignment|\bmultiple sequence|\bmsa\b|\bblast\b|\bhmm\b|\bhmmer/i, '序列比对与同源搜索'],
  [/\blab automation|\bliquid handl|\bopentrons|\blims\b|\belectronic lab notebook/i, '实验室自动化与数据管理'],
  [/\bawesome\b|\bcurated list|\bcollection of/i, '精选开源资源导航'],
  [/\bdataset|\bbenchmark|\batlas\b|\bcorpus\b/i, '生物数据集与评测基准'],
];

function detectToolKindZh(text: string, isAwesome: boolean): string {
  if (isAwesome) return '精选生物开源资源导航清单';
  if (/\b(dataset|benchmark|corpus)\b/i.test(text)) return '开源数据集与评测基准';
  if (/\b(model|weights|checkpoint|pretrained|llm|transformer)\b/i.test(text)) return '预训练模型与 AI 推理工具';
  if (/\b(desktop|gui|app|workbench|interface|studio|editor|viewer)\b/i.test(text)) return '交互式桌面/网页应用工具';
  if (/\b(web|browser|react|vue|canvas|webgl|space)\b/i.test(text)) return '网页交互工具与在线应用';
  if (/\b(parser|converter|reader|writer|format|extractor|import|export)\b/i.test(text)) return '数据格式解析与转换工具';
  if (/\b(workflow|pipeline|automation|galaxy|snakemake|nextflow|nf-core)\b/i.test(text)) return '自动化计算与分析工作流';
  if (/\b(plugin|extension|add-on|addon|node)\b/i.test(text)) return '扩展插件与生态组件';
  if (/\b(simulator|simulation|solver|engine)\b/i.test(text)) return '数值计算与仿真引擎';
  return '开源生物软件与工具库';
}

function getPlatformContextZh(repo: RepoRecord): string {
  switch (repo.platformId) {
    case 'gitlab':
      return '托管于 GitLab 的';
    case 'huggingface':
      return '发布在 Hugging Face 的';
    case 'zenodo':
      return '归档于 Zenodo (带 DOI) 的';
    case 'bioconductor':
      return 'R 语言 (Bioconductor/CRAN) 生态的';
    case 'conda-pypi':
      return 'Bioconda/PyPI 软件包生态的';
    case 'biotools':
      return 'bio.tools / RSD 科研目录收录的';
    case 'workflows':
      return 'Galaxy / nf-core / WorkflowHub 工作流平台的';
    case 'journals':
      return '生物信息学期刊 (Bioinformatics/NAR/Genome Biology 等) 发表的';
    case 'sourceforge':
      return 'SourceForge 经典开源';
    case 'julia-matlab':
      return `${repo.language || 'Julia/MATLAB'} 生态的`;
    case 'academic-web':
      return '课题组/官方主页发布的';
    default:
      return repo.language && repo.language !== 'Other' ? `基于 ${repo.language} 的` : '';
  }
}

const cacheByCatalog = new WeakMap<LoadedCatalog, Map<number, BilingualDesc>>();

export function getBilingualDescription(
  repo: RepoRecord,
  catalog: LoadedCatalog,
  curatedZh?: Record<string, string>
): BilingualDesc {
  let map = cacheByCatalog.get(catalog);
  if (!map) {
    map = new Map<number, BilingualDesc>();
    cacheByCatalog.set(catalog, map);
  }
  const hit = map.get(repo.id);
  if (hit) return hit;

  const curated = curatedZh?.[repo.fullNameLower];
  const rawDesc = repo.desc.trim();

  if (curated) {
    const res: BilingualDesc = {
      zh: curated,
      en: rawDesc,
      hasCuratedZh: true,
      originalIsZh: false,
    };
    map.set(repo.id, res);
    return res;
  }

  if (rawDesc && CJK_RE.test(rawDesc)) {
    const res: BilingualDesc = {
      zh: rawDesc,
      en: '',
      hasCuratedZh: false,
      originalIsZh: true,
    };
    map.set(repo.id, res);
    return res;
  }

  // Synthesize crisp scholarly Chinese summary from domain, subcategory, platform & glossary hits
  const combined = `${repo.fullName} ${rawDesc} ${repo.topicsLower}`;
  const dom = catalog.meta.domains[repo.primaryDomIdx];
  const domZh = dom ? dom.name_zh : '生物信息';
  const sub = repo.subIdxs.length > 0 ? catalog.subcategories[repo.subIdxs[0]] : undefined;
  const subZh = sub ? sub.name_zh : '';

  const matchedTerms: string[] = [];
  for (let i = 0; i < BIO_GLOSSARY.length; i++) {
    const [re, label] = BIO_GLOSSARY[i];
    if (re.test(combined) && !matchedTerms.includes(label)) {
      matchedTerms.push(label);
      if (matchedTerms.length >= 3) break;
    }
  }

  const ctxZh = getPlatformContextZh(repo);
  const kindZh = detectToolKindZh(combined, repo.isAwesome);
  const scopeZh = subZh ? `${domZh}（${subZh}）` : domZh;
  const focusZh =
    matchedTerms.length > 0
      ? `，涵盖${matchedTerms.join('、')}`
      : rawDesc
      ? ''
      : '，用于生物学研究与数据分析';

  const zh = `${ctxZh}${scopeZh}领域${kindZh}${focusZh}。`;
  const en = rawDesc || `${dom?.name_en || 'Biology'}${sub ? ` · ${sub.name_en}` : ''} open-source tool.`;

  const res: BilingualDesc = {
    zh,
    en,
    hasCuratedZh: false,
    originalIsZh: false,
  };
  map.set(repo.id, res);
  return res;
}

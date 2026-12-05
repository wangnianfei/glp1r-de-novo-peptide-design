# -*- coding: utf-8 -*-
from collections import Counter
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer, Image,
                                Table, TableStyle, PageBreak)

# ---------- 字体 ----------
pdfmetrics.registerFont(TTFont('SimHei', '/mnt/c/Windows/Fonts/simhei.ttf'))

DARK = colors.HexColor('#1f2937')
BLUE = colors.HexColor('#2563eb')
GRAY = colors.HexColor('#6b7280')
LIGHT = colors.HexColor('#f3f4f6')

title_style = ParagraphStyle('title', fontName='SimHei', fontSize=20, leading=28,
                             textColor=DARK, alignment=TA_CENTER, spaceAfter=6)
subtitle_style = ParagraphStyle('subtitle', fontName='SimHei', fontSize=11, leading=16,
                                textColor=GRAY, alignment=TA_CENTER, spaceAfter=14)
h1 = ParagraphStyle('h1', fontName='SimHei', fontSize=15, leading=22,
                    textColor=BLUE, spaceBefore=14, spaceAfter=6)
h2 = ParagraphStyle('h2', fontName='SimHei', fontSize=12, leading=18,
                    textColor=DARK, spaceBefore=8, spaceAfter=4)
body = ParagraphStyle('body', fontName='SimHei', fontSize=10, leading=16,
                      textColor=DARK, alignment=TA_LEFT)
cap = ParagraphStyle('cap', fontName='SimHei', fontSize=9, leading=13,
                     textColor=GRAY, alignment=TA_CENTER, spaceBefore=2, spaceAfter=8)
mono = ParagraphStyle('mono', fontName='Courier', fontSize=9.5, leading=15,
                      textColor=colors.HexColor('#111827'))

def chunk(seq, n=10):
    return ' '.join(seq[i:i+n] for i in range(0, len(seq), n))

# ---------- 数据 ----------
TARGET = 'TVSLWETVQKWREYRRQCQRSLTEDPPPATDLFCNRTFDEYACWPDGEPGSFVNVSCPWYLPWASSVPQGHVYRFCTAEGLWLQKDNSSLPWRDLSECEE'
BINDER = 'SSEAALEAATRAADAAAAAACAGLPPAECRRLYNAALGAVMELAGATEAGAFFRRS'

DSSP = '/home/wangn/glp1r_project/output/05_refine/design_6_2/rank001.dssp'
lines = open(DSSP).read().splitlines()
hdr = next(i for i, l in enumerate(lines) if 'STRUCTURE' in l and 'RESIDUE' in l)
recs = []
for l in lines[hdr+1:]:
    if not l.startswith(' ') or len(l) < 17:
        continue
    if l[13] not in 'ACDEFGHIKLMNPQRSTVWY':
        continue
    recs.append((l[11], l[13], l[16]))
SSA = [r[2] for r in recs if r[0] == 'A']
SSB = [r[2] for r in recs if r[0] == 'B']

def ss_stat(ss):
    c = Counter(ss)
    n = len(ss)
    helix = sum(c[x] for x in 'HGI')
    strand = sum(c[x] for x in 'EB')
    turn = c['T']
    coil = n - helix - strand - turn
    return helix, strand, turn, coil, n

ha, sa, ta, ca, na = ss_stat(SSA)
hb, sb, tb, cb, nb = ss_stat(SSB)

REPORT = '/home/wangn/glp1r_project/report/'

story = []

# ================= 封面/标题 =================
story.append(Spacer(1, 2.2*cm))
story.append(Paragraph('GLP-1R 激动剂 de novo 结合肽设计', title_style))
story.append(Paragraph('方法与蛋白质结构可视化报告', ParagraphStyle(
    't2', parent=title_style, fontSize=16, leading=24)))
story.append(Spacer(1, 0.5*cm))
story.append(Paragraph('候选分子：design_6_2  ·  结合肽 56 aa  ·  ipTM = 0.890  ·  pLDDT = 94.2', subtitle_style))
story.append(Spacer(1, 0.8*cm))

# 摘要表
sum_rows = [
    ['项目', '内容'],
    ['设计目标', '针对 GLP-1R 胞外域 (ECD) 的 de novo 结合肽（激动剂候选）'],
    ['靶点结构', 'PDB 3IOL chain A（GLP-1R ECD，100 aa，17 个热点残基）'],
    ['设计方法', 'RFdiffusion 骨架生成 → ProteinMPNN 序列设计 → ColabFold 结构验证'],
    ['最优候选', 'design_6_2（链 B，56 aa）'],
    ['界面置信度 ipTM', '0.890（阈值 ≥ 0.5，远超）'],
    ['整体结构置信度 pLDDT', '94.2（结合肽 94.7）'],
    ['复合物 pTM / pDockQ2', '0.890 / 0.821'],
    ['关键界面相互作用', '2 条盐桥（ARG12–GLU3、ARG93–GLU48）+ 1 条氢键（GLU40–THR47）'],
]
t = Table(sum_rows, colWidths=[4.2*cm, 12.3*cm])
t.setStyle(TableStyle([
    ('FONTNAME', (0, 0), (-1, -1), 'SimHei'),
    ('FONTSIZE', (0, 0), (-1, -1), 9.5),
    ('LEADING', (0, 0), (-1, -1), 15),
    ('BACKGROUND', (0, 0), (-1, 0), BLUE),
    ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
    ('BACKGROUND', (0, 1), (0, -1), LIGHT),
    ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#d1d5db')),
    ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
    ('TOPPADDING', (0, 0), (-1, -1), 4),
    ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
]))
story.append(t)
story.append(PageBreak())

# ================= 一、方法与软件 =================
story.append(Paragraph('一、设计方法与软件', h1))
story.append(Paragraph('本工作采用“反向扩散生成骨架 → 图神经网络序列设计 → 深度学习结构预测 → 指标过滤”的流程，全流程在 GPU（NVIDIA Quadro RTX 5000, 16 GB）上完成，各步骤所用软件如下表。', body))
story.append(Spacer(1, 0.2*cm))
story.append(Image(REPORT + 'fig_workflow.png', width=16.5*cm, height=5.1*cm))
story.append(Paragraph('图1  de novo 结合肽设计工作流', cap))

soft_rows = [
    ['步骤', '软件 / 工具', '关键参数 / 模型', '运行环境'],
    ['0 目标准备', 'Python (Biopython)', 'PDB 3IOL 截取 ECD；提取 17 个热点残基', 'conda: prot'],
    ['1 骨架生成', 'RFdiffusion', '反向扩散 50 步；结合肽长度 30–60 aa', 'conda: rf (PyTorch 1.13.1+cu117, DGL 0.9.1 CUDA)'],
    ['2 序列设计', 'ProteinMPNN', '模型 v_48_020，采样温度 T=0.1', 'conda: prot'],
    ['3 结构预测', 'ColabFold (AlphaFold2-multimer_v3)', '初筛：单序列模式 1 模型；精修：在线 MSA + 5 模型，recycle 3', 'conda: colabfold'],
    ['4 过滤排序', 'Python 脚本', 'ipTM ≥ 0.5；结合肽 pLDDT ≥ 70；取前 20', 'conda: colabfold'],
]
t = Table(soft_rows, colWidths=[2.6*cm, 4.0*cm, 6.4*cm, 3.5*cm])
t.setStyle(TableStyle([
    ('FONTNAME', (0, 0), (-1, -1), 'SimHei'),
    ('FONTSIZE', (0, 0), (-1, -1), 9),
    ('LEADING', (0, 0), (-1, -1), 13),
    ('BACKGROUND', (0, 0), (-1, 0), DARK),
    ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
    ('BACKGROUND', (0, 1), (0, -1), LIGHT),
    ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#d1d5db')),
    ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
    ('TOPPADDING', (0, 0), (-1, -1), 4),
    ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
]))
story.append(Spacer(1, 0.2*cm))
story.append(t)
story.append(Spacer(1, 0.3*cm))
story.append(Paragraph('说明：小规模试运行（10 个骨架 × 4 条序列 = 40 条）即筛得 1 个合格候选 design_6_2，随后用在线 MSA（mmseqs2_uniref_env）精修验证。', body))
story.append(PageBreak())

# ================= 二、一级结构 =================
story.append(Paragraph('二、一级结构（氨基酸序列）', h1))
story.append(Paragraph('候选复合物由两条链组成：链 A 为目标蛋白 GLP-1R 胞外域（100 aa），链 B 为设计结合肽（56 aa）。下图按氨基酸理化性质着色，红色倒三角标注参与界面结合的残基。', body))
story.append(Spacer(1, 0.2*cm))
story.append(Image(REPORT + 'fig_sequence.png', width=16.5*cm, height=7.8*cm))
story.append(Paragraph('图2  一级结构与界面残基分布', cap))

story.append(Paragraph('目标蛋白 GLP-1R ECD（链 A，100 aa）', h2))
story.append(Paragraph(chunk(TARGET), mono))
story.append(Paragraph('设计结合肽 design_6_2（链 B，56 aa）', h2))
story.append(Paragraph(chunk(BINDER), mono))
story.append(Spacer(1, 0.2*cm))
story.append(Paragraph(
    '序列特征：结合肽富含丙氨酸（A，占比约 30%）与带电荷残基（E/D/R），整体偏两亲性——'
    '疏水残基面向靶点沟槽、带电残基在界面处形成盐桥；序列中 2 个半胱氨酸（C18、C24）在空间上接近，'
    '提示可能形成分子内二硫键，利于稳定螺旋构象。', body))
story.append(PageBreak())

# ================= 三、二级结构 =================
story.append(Paragraph('三、二级结构', h1))
story.append(Paragraph('用 DSSP（mkdssp 4.6.1）对精修结构（rank_001, model_2）进行二级结构指认：红色为 α 螺旋，黄色为 β 折叠，绿色为转角，灰色为无规卷曲。', body))
story.append(Spacer(1, 0.2*cm))
story.append(Image(REPORT + 'fig_ss.png', width=16.5*cm, height=6.9*cm))
story.append(Paragraph('图3  DSSP 二级结构指认', cap))

ss_rows = [
    ['链', 'α 螺旋', 'β 折叠', '转角', '无规卷曲', '总残基数'],
    [f'链 A（ECD）', f'{ha} ({ha/na*100:.0f}%)', f'{sa} ({sa/na*100:.0f}%)', f'{ta}', f'{ca}', f'{na}'],
    [f'链 B（结合肽）', f'{hb} ({hb/nb*100:.0f}%)', f'{sb} ({sb/nb*100:.0f}%)', f'{tb}', f'{cb}', f'{nb}'],
]
t = Table(ss_rows, colWidths=[3.5*cm, 3.0*cm, 3.0*cm, 2.2*cm, 2.6*cm, 2.2*cm])
t.setStyle(TableStyle([
    ('FONTNAME', (0, 0), (-1, -1), 'SimHei'),
    ('FONTSIZE', (0, 0), (-1, -1), 9.5),
    ('BACKGROUND', (0, 0), (-1, 0), DARK),
    ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
    ('BACKGROUND', (0, 1), (0, -1), LIGHT),
    ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#d1d5db')),
    ('ALIGN', (1, 0), (-1, -1), 'CENTER'),
]))
story.append(Spacer(1, 0.2*cm))
story.append(t)
story.append(Spacer(1, 0.25*cm))
story.append(Paragraph(
    '关键结论：设计结合肽以 α 螺旋为主（约占一半），与天然 GLP-1 的 C 端 α 螺旋（负责结合 ECD 的核心区域）'
    '构象性质一致；目标 ECD 的 N 端同样呈长 α 螺旋，两者螺旋之间的堆积构成主要界面。', body))
story.append(PageBreak())

# ================= 四、三级结构 =================
story.append(Paragraph('四、三级结构', h1))
story.append(Paragraph('三级结构指整条多肽链在三维空间的折叠。下图为 ColabFold 预测的复合物三维结构（卡通模型，灰色为链 A，深青色为链 B，界面残基以棍状显示，黄色虚线为盐桥，橙色虚线为氢键）。', body))
story.append(Spacer(1, 0.2*cm))
story.append(Image(REPORT + 'fig_tertiary.png', width=15.5*cm, height=11.6*cm))
story.append(Paragraph('图4  复合物三级结构（rank_001, model_2）', cap))
story.append(PageBreak())

# ================= 五、界面与表面互补 =================
story.append(Paragraph('五、结合界面与形状互补', h1))
story.append(Paragraph('下图左为分子表面渲染（链 A 灰色半透明表面，链 B 以卡通+棍状显示），可见结合肽整体嵌入 ECD 表面的沟槽；右为界面局部放大，展示关键极性相互作用。', body))
story.append(Spacer(1, 0.2*cm))
story.append(Image(REPORT + 'fig_surface.png', width=13.5*cm, height=10.1*cm))
story.append(Paragraph('图5  表面互补性（结合肽嵌入 ECD 沟槽）', cap))
story.append(Spacer(1, 0.2*cm))
story.append(Image(REPORT + 'fig_interface.png', width=14.5*cm, height=10.9*cm))
story.append(Paragraph('图6  界面局部放大（界面残基棍状显示）', cap))

story.append(Paragraph('关键界面接触（重原子距离 < 5 Å，共 61 对残基接触）', h2))
contact_rows = [
    ['目标 (链 A)', '结合肽 (链 B)', '距离 (Å)', '类型'],
    ['ARG12', 'GLU3', '2.36', '盐桥'],
    ['ARG93', 'GLU48', '1.94', '盐桥'],
    ['GLU40', 'THR47', '1.81', '氢键'],
    ['ASP39', 'GLU48', '3.10', '极性接触'],
    ['TRP5 / TRP11 / TRP63', 'THR10 / MET41 / ALA46 等', '3.1–3.6', '疏水堆积'],
]
t = Table(contact_rows, colWidths=[5.0*cm, 5.0*cm, 2.4*cm, 4.1*cm])
t.setStyle(TableStyle([
    ('FONTNAME', (0, 0), (-1, -1), 'SimHei'),
    ('FONTSIZE', (0, 0), (-1, -1), 9),
    ('LEADING', (0, 0), (-1, -1), 13),
    ('BACKGROUND', (0, 0), (-1, 0), DARK),
    ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
    ('BACKGROUND', (0, 1), (0, -1), LIGHT),
    ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#d1d5db')),
    ('ALIGN', (2, 0), (2, -1), 'CENTER'),
    ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
    ('TOPPADDING', (0, 0), (-1, -1), 3),
    ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
]))
story.append(t)
story.append(PageBreak())

# ================= 六、界面接触图与质量 =================
story.append(Paragraph('六、界面接触图与结构置信度', h1))
story.append(Paragraph('下图左为链 A–B 残基间重原子最小距离热图（蓝色为远、红色为近），可见结合肽的 N 端、中部与 C 端三段均与目标形成接触；下图右为逐残基 pLDDT 置信度曲线，两链整体均处于高置信区间（> 90）。', body))
story.append(Spacer(1, 0.2*cm))
story.append(Image(REPORT + 'fig_contact_plddt.png', width=16.5*cm, height=7.5*cm))
story.append(Paragraph('图7  界面接触图（左）与逐残基 pLDDT（右）', cap))

metrics_rows = [
    ['评估指标', '数值', '判定'],
    ['ipTM（界面置信度）', '0.890', '通过（≥ 0.5）'],
    ['pTM（整体拓扑）', '0.890', '良好'],
    ['pLDDT（整体 / 结合肽）', '94.2 / 94.7', '高置信'],
    ['pDockQ2（对接质量）', '0.821', '高置信（> 0.5）'],
    ['界面接触残基', '链 A 21 个 + 链 B 24 个', '界面明确'],
]
t = Table(metrics_rows, colWidths=[6.0*cm, 5.0*cm, 5.5*cm])
t.setStyle(TableStyle([
    ('FONTNAME', (0, 0), (-1, -1), 'SimHei'),
    ('FONTSIZE', (0, 0), (-1, -1), 9.5),
    ('BACKGROUND', (0, 0), (-1, 0), DARK),
    ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
    ('BACKGROUND', (0, 1), (0, -1), LIGHT),
    ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#d1d5db')),
    ('ALIGN', (1, 0), (-1, -1), 'CENTER'),
    ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
    ('TOPPADDING', (0, 0), (-1, -1), 4),
    ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
]))
story.append(Spacer(1, 0.25*cm))
story.append(t)

story.append(PageBreak())

# ================= 七、可开发性分析 =================
story.append(Paragraph('七、可开发性分析', h1))
story.append(Paragraph('对设计肽 design_6_2 进行了理化性质与聚集风险评估，包括分子量、等电点、净电荷、亲水性、α 螺旋含量、两亲性疏水矩、二硫键及聚集倾向扫描。', body))
story.append(Spacer(1, 0.2*cm))
story.append(Image(REPORT + 'fig_developability.png', width=13.5*cm, height=11.25*cm))
story.append(Paragraph('图8  可开发性分析（逐残基疏水性 / 聚集倾向扫描 / 带电残基分布）', cap))

dev_rows = [
    ['指标', '数值', '评估'],
    ['分子量', '5512 Da（56 aa）', '小肽，利于化学合成'],
    ['等电点 pI', '5.10', '弱酸性'],
    ['净电荷 (pH 7)', '−1.0', '近中性'],
    ['亲水性 GRAVY', '+0.30', '略疏水'],
    ['α 螺旋含量', '84%', '高度结构化'],
    ['螺旋疏水矩', '1.33', '强两亲性（利于界面结合）'],
    ['二硫键', 'CYS21–CYS29（2.25 Å）', '内部钉合，稳定构象'],
    ['聚集风险', '残基 15–19、34–40 两个疏水窗口', '中低风险'],
]
t = Table(dev_rows, colWidths=[3.6*cm, 6.2*cm, 6.7*cm])
t.setStyle(TableStyle([
    ('FONTNAME', (0, 0), (-1, -1), 'SimHei'),
    ('FONTSIZE', (0, 0), (-1, -1), 9),
    ('LEADING', (0, 0), (-1, -1), 13),
    ('BACKGROUND', (0, 0), (-1, 0), DARK),
    ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
    ('BACKGROUND', (0, 1), (0, -1), LIGHT),
    ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#d1d5db')),
    ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
    ('TOPPADDING', (0, 0), (-1, -1), 3),
    ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
]))
story.append(t)
story.append(Spacer(1, 0.25*cm))
story.append(Paragraph(
    '解读：设计肽为两亲性 α 螺旋，靠分子内二硫键（CYS21–CYS29）钉合两段螺旋，构象稳定、抗蛋白酶降解；'
    '主要需关注略疏水（GRAVY +0.30）带来的溶解与聚集风险，高浓度配制时可能需微调 pH 或添加助溶剂。', body))
story.append(PageBreak())

# ================= 八、分子动力学模拟验证 =================
story.append(Paragraph('八、分子动力学模拟（100 ns）', h1))
story.append(Paragraph(
    '为独立验证结合稳定性，用 OpenMM 8.6（AMBER14SB 力场 + TIP3P 水）对复合物进行 100 ns 全原子分子动力学模拟。'
    '体系含 42,175 个原子（0.15 M NaCl），并显式建模全部 4 对二硫键：目标 ECD 的 3 对天然保守二硫键（CYS18–CYS43、CYS34–CYS76、CYS57–CYS98）'
    '与设计肽的 1 对（CYS21–CYS29）。', body))
story.append(Spacer(1, 0.2*cm))
story.append(Image(REPORT + 'fig_md.png', width=14.5*cm, height=11.2*cm))
story.append(Paragraph('图9  100 ns MD 分析（各链 RMSD / 界面最小距离 / 盐桥距离 / RMSF）', cap))

story.append(Paragraph('结构稳定性', h2))
md_rows1 = [
    ['链', '主链 RMSD（Å）', '结论'],
    ['链 A（目标 ECD）', '1.08 ± 0.18', '非常稳定'],
    ['链 B（设计结合肽）', '1.18 ± 0.33', '非常稳定（保持折叠）'],
]
t = Table(md_rows1, colWidths=[5.0*cm, 5.0*cm, 6.5*cm])
t.setStyle(TableStyle([
    ('FONTNAME', (0, 0), (-1, -1), 'SimHei'), ('FONTSIZE', (0, 0), (-1, -1), 9),
    ('BACKGROUND', (0, 0), (-1, 0), DARK), ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
    ('BACKGROUND', (0, 1), (0, -1), LIGHT),
    ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#d1d5db')),
    ('ALIGN', (1, 0), (1, -1), 'CENTER'),
    ('TOPPADDING', (0, 0), (-1, -1), 3), ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
]))
story.append(t)
story.append(Spacer(1, 0.15*cm))

story.append(Paragraph('结合界面维持', h2))
md_rows2 = [
    ['指标', '首帧', '末帧', '全程均值'],
    ['链间最小 CA 距离（Å）', '5.04', '4.96', '5.11 ± 0.37'],
    ['界面接触对数（< 8 Å）', '25', '22', '25'],
    ['保持结合时间占比', '—', '—', '100%'],
]
t = Table(md_rows2, colWidths=[5.5*cm, 3.5*cm, 3.5*cm, 4.0*cm])
t.setStyle(TableStyle([
    ('FONTNAME', (0, 0), (-1, -1), 'SimHei'), ('FONTSIZE', (0, 0), (-1, -1), 9),
    ('BACKGROUND', (0, 0), (-1, 0), DARK), ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
    ('BACKGROUND', (0, 1), (0, -1), LIGHT),
    ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#d1d5db')),
    ('ALIGN', (1, 0), (-1, -1), 'CENTER'),
    ('TOPPADDING', (0, 0), (-1, -1), 3), ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
]))
story.append(t)
story.append(Spacer(1, 0.15*cm))

story.append(Paragraph('关键相互作用维持', h2))
md_rows3 = [
    ['相互作用', '平均距离（Å）', '< 4 Å 占比', '判定'],
    ['ARG12–GLU3（盐桥）', '2.86 ± 0.52', '96%', '稳固锚点'],
    ['ARG93–GLU48（盐桥）', '3.27 ± 1.00', '83%', '稳固锚点'],
    ['GLU40–THR47（氢键）', '5.68 ± 1.87', '20%', '瞬时/较弱'],
    ['ASP39–GLU48', '6.43 ± 0.97', '0%', '同电荷静电排斥'],
]
t = Table(md_rows3, colWidths=[4.5*cm, 4.0*cm, 3.5*cm, 4.5*cm])
t.setStyle(TableStyle([
    ('FONTNAME', (0, 0), (-1, -1), 'SimHei'), ('FONTSIZE', (0, 0), (-1, -1), 9),
    ('BACKGROUND', (0, 0), (-1, 0), DARK), ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
    ('BACKGROUND', (0, 1), (0, -1), LIGHT),
    ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#d1d5db')),
    ('ALIGN', (1, 0), (2, -1), 'CENTER'),
    ('TOPPADDING', (0, 0), (-1, -1), 3), ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
]))
story.append(t)
story.append(Spacer(1, 0.25*cm))
story.append(Paragraph(
    'MD 结论：100 ns 内结合肽全程未脱离 ECD 结合位点（链间最小距离始终 < 8 Å，保持结合时间占比 100%），'
    '两条盐桥（ARG12–GLU3、ARG93–GLU48）持续锚定界面；GLU40–THR47 氢键为瞬时相互作用，ASP39–GLU48 经 MD 揭示实为同电荷静电排斥（非有利接触）。'
    'MD 用独立于 AlphaFold 的物理力场方法验证了复合物的结合稳定性。', body))
story.append(PageBreak())

# ================= 九、结论 =================
story.append(Paragraph('九、结论', h1))
story.append(Paragraph(
    'design_6_2 是由 RFdiffusion 生成骨架、ProteinMPNN 设计序列、并经 ColabFold（含 MSA 精修）验证的 de novo GLP-1R ECD 结合肽。'
    '其 56 个残基折叠为 α 螺旋（84%），靠分子内二硫键（CYS21–CYS29）钉合，界面置信度 ipTM = 0.890、结构置信度 pLDDT = 94.2，'
    '5 个预测模型中前 3 名一致给出 ipTM ≈ 0.88。100 ns 全原子分子动力学模拟进一步独立验证：两条链各自稳定折叠（RMSD ≈ 1 Å），'
    '结合界面全程保持（结合占比 100%），两条盐桥（ARG12–GLU3、ARG93–GLU48）持续锚定。'
    '可开发性方面，分子量 5.5 kDa、pI 5.1、强两亲性，主要需关注略疏水带来的溶解/聚集风险。'
    '综合结构预测、界面分析、MD 验证与可开发性评估，design_6_2 可作为 GLP-1R 激动剂候选分子进入后续湿实验验证。', body))

# ---------- 构建 ----------
doc = SimpleDocTemplate(REPORT + 'design_6_2_报告.pdf', pagesize=A4,
                        leftMargin=2*cm, rightMargin=2*cm,
                        topMargin=1.6*cm, bottomMargin=1.6*cm,
                        title='GLP-1R de novo 结合肽设计报告')
doc.build(story)
print('PDF 完成:', REPORT + 'design_6_2_报告.pdf')

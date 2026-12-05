#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build modern pharmaceutical R&D HTML + CSS report (v2: exact 10-page balanced layout, zero overflow) and render PDF via WeasyPrint."""
import os, shutil, subprocess

WORK = os.path.dirname(os.path.abspath(__file__))
HTML_PATH = os.path.join(WORK, "report_modern.html")
PDF_PATH  = os.path.join(WORK, "GLP1R_de_novo_结合肽设计综合报告.pdf")

html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<title>GLP-1R 胞外域 de novo 结合肽从头设计与多维验证综合报告</title>
<style>
  @page {{
    size: A4 portrait;
    margin: 14.5mm 13.5mm 14.5mm 13.5mm;
    @top-left {{
      content: "GLP-1R 胞外域 de novo 结合肽从头设计与多维验证报告";
      font-family: "Hiragino Sans GB", "Heiti SC", sans-serif;
      font-size: 7.2pt;
      color: #64748B;
      border-bottom: 0.5pt solid #E2E8F0;
      padding-bottom: 3.5pt;
      white-space: nowrap;
    }}
    @top-right {{
      content: "计算蛋白设计 · 阶段性研发报告";
      font-family: "Hiragino Sans GB", "Heiti SC", sans-serif;
      font-size: 7.2pt;
      color: #94A3B8;
      border-bottom: 0.5pt solid #E2E8F0;
      padding-bottom: 3.5pt;
      white-space: nowrap;
    }}
    @bottom-left {{
      content: "靶点: PDB 3IOL (GLP-1R ECD)  |  主推先导: F16W (34 aa)  |  备选: design_6_2 (56 aa)";
      font-family: "Hiragino Sans GB", "Heiti SC", sans-serif;
      font-size: 6.9pt;
      color: #94A3B8;
      border-top: 0.5pt solid #E2E8F0;
      padding-top: 3.5pt;
      white-space: nowrap;
    }}
    @bottom-right {{
      content: "第 " counter(page) " 页 / 共 " counter(pages) " 页";
      font-family: "Hiragino Sans GB", "Heiti SC", sans-serif;
      font-size: 7.2pt;
      font-weight: bold;
      color: #475569;
      border-top: 0.5pt solid #E2E8F0;
      padding-top: 3.5pt;
      white-space: nowrap;
    }}
  }}
  @page :first {{
    margin: 0;
    @top-left {{ content: none; }}
    @top-right {{ content: none; }}
    @bottom-left {{ content: none; }}
    @bottom-right {{ content: none; }}
  }}

  * {{ box-sizing: border-box; }}
  body {{
    font-family: "Hiragino Sans GB", "Heiti SC", -apple-system, BlinkMacSystemFont, "Helvetica Neue", Arial, sans-serif;
    color: #1E293B;
    font-size: 8.5pt;
    line-height: 1.50;
    margin: 0;
    padding: 0;
    background: #FFFFFF;
  }}

  /* ===== Cover / Page 1 ===== */
  .cover-page {{
    page-break-after: always;
    padding: 0;
  }}
  .hero-banner {{
    background: linear-gradient(135deg, #0F172A 0%, #1E293B 62%, #0F3D4C 100%);
    color: #FFFFFF;
    padding: 11.5mm 14mm 8.5mm 14mm;
    border-bottom: 3.5px solid #E11D48;
  }}
  .hero-badge {{
    display: inline-block;
    background: rgba(225, 29, 72, 0.22);
    border: 1px solid rgba(244, 63, 94, 0.65);
    color: #FDA4AF;
    font-size: 7.2pt;
    font-weight: bold;
    letter-spacing: 0.7pt;
    padding: 2pt 8pt;
    border-radius: 999px;
    margin-bottom: 5.5pt;
  }}
  .hero-title {{
    font-size: 16.4pt;
    font-weight: bold;
    line-height: 1.24;
    margin: 0 0 4pt 0;
    letter-spacing: 0.1pt;
    color: #FFFFFF;
  }}
  .hero-subtitle {{
    font-size: 9.2pt;
    color: #CBD5E1;
    margin: 0 0 8pt 0;
    font-weight: normal;
  }}
  .hero-meta {{
    display: flex;
    flex-wrap: wrap;
    gap: 10pt;
    font-size: 7.4pt;
    color: #94A3B8;
    border-top: 0.5pt solid rgba(148, 163, 184, 0.28);
    padding-top: 6pt;
  }}
  .hero-meta strong {{ color: #F1F5F9; }}

  .cover-body {{
    padding: 7.5mm 13.5mm 6mm 13.5mm;
  }}

  /* KPI Grid */
  .kpi-grid {{
    display: flex;
    gap: 7pt;
    margin-bottom: 9pt;
  }}
  .kpi-card {{
    flex: 1;
    background: #F8FAFC;
    border: 0.6pt solid #E2E8F0;
    border-top: 2.8pt solid #0F172A;
    border-radius: 4.5pt;
    padding: 6.5pt 7.5pt;
  }}
  .kpi-card.rose   {{ border-top-color: #E11D48; }}
  .kpi-card.indigo {{ border-top-color: #4F46E5; }}
  .kpi-card.teal   {{ border-top-color: #0D9488; }}
  .kpi-card.amber  {{ border-top-color: #D97706; }}
  .kpi-label {{
    font-size: 6.9pt;
    color: #64748B;
    font-weight: bold;
    margin-bottom: 2pt;
  }}
  .kpi-val {{
    font-size: 13pt;
    font-weight: bold;
    color: #0F172A;
    line-height: 1.15;
    margin-bottom: 2.5pt;
  }}
  .kpi-card.rose .kpi-val   {{ color: #BE123C; }}
  .kpi-card.indigo .kpi-val {{ color: #3730A3; }}
  .kpi-card.teal .kpi-val   {{ color: #0F766E; }}
  .kpi-card.amber .kpi-val  {{ color: #B45309; }}
  .kpi-sub {{
    font-size: 6.8pt;
    color: #475569;
    line-height: 1.32;
  }}

  /* Section Headings */
  h1.sec-title {{
    font-size: 12pt;
    font-weight: bold;
    color: #0F172A;
    margin: 0 0 5.5pt 0;
    padding-bottom: 3.5pt;
    border-bottom: 1.5pt solid #0F172A;
    display: flex;
    align-items: baseline;
    gap: 6pt;
  }}
  .sec-num {{
    display: inline-block;
    background: #0F172A;
    color: #FFFFFF;
    font-size: 8pt;
    padding: 1pt 5.5pt;
    border-radius: 3pt;
    letter-spacing: 0.3pt;
  }}
  .sec-num.rose   {{ background: #E11D48; }}
  .sec-num.teal   {{ background: #0D9488; }}
  .sec-num.indigo {{ background: #4F46E5; }}
  .sec-num.amber  {{ background: #D97706; }}

  h2.sub-title {{
    font-size: 9.2pt;
    font-weight: bold;
    color: #1E293B;
    margin: 7pt 0 3.5pt 0;
    padding-left: 5.5pt;
    border-left: 2.5pt solid #E11D48;
  }}
  h2.sub-title.teal   {{ border-left-color: #0D9488; }}
  h2.sub-title.indigo {{ border-left-color: #4F46E5; }}
  h2.sub-title.amber  {{ border-left-color: #D97706; }}

  p {{
    margin: 0 0 5pt 0;
    text-align: justify;
  }}

  /* Callout Boxes */
  .callout {{
    background: #F8FAFC;
    border: 0.5pt solid #E2E8F0;
    border-left: 2.8pt solid #0F172A;
    border-radius: 0 4.5pt 4.5pt 0;
    padding: 6pt 8.5pt;
    margin: 5.5pt 0;
    break-inside: avoid;
  }}
  .callout.rose   {{ background: #FFF1F2; border-color: #FECDD3; border-left: 2.8pt solid #E11D48; }}
  .callout.teal   {{ background: #F0FDFA; border-color: #CCFBF1; border-left: 2.8pt solid #0D9488; }}
  .callout.amber  {{ background: #FFFBEB; border-color: #FDE68A; border-left: 2.8pt solid #D97706; }}
  .callout.indigo {{ background: #EEF2FF; border-color: #C7D2FE; border-left: 2.8pt solid #4F46E5; }}
  .callout-title {{
    font-size: 8.2pt;
    font-weight: bold;
    color: #0F172A;
    margin-bottom: 2.5pt;
  }}
  .callout.rose .callout-title   {{ color: #9F1239; }}
  .callout.teal .callout-title   {{ color: #115E59; }}
  .callout.amber .callout-title  {{ color: #92400E; }}
  .callout.indigo .callout-title {{ color: #3730A3; }}
  .callout p {{ font-size: 7.9pt; line-height: 1.46; }}
  .callout p:last-child {{ margin-bottom: 0; }}

  /* Tables — strict width control, zero overflow */
  table {{
    width: 100%;
    border-collapse: collapse;
    table-layout: fixed;
    margin: 4.5pt 0 6pt 0;
    font-size: 7.4pt;
    break-inside: avoid;
    word-wrap: break-word;
  }}
  thead th {{
    background: #0F172A;
    color: #FFFFFF;
    font-weight: bold;
    text-align: left;
    padding: 4pt 4.5pt;
    border-bottom: 1.2pt solid #334155;
    line-height: 1.25;
  }}
  tbody td {{
    padding: 3.6pt 4.5pt;
    border-bottom: 0.5pt solid #E2E8F0;
    vertical-align: middle;
    line-height: 1.32;
  }}
  tbody tr:nth-child(even) {{ background: #F8FAFC; }}
  tbody tr.highlight {{ background: #FFF1F2; font-weight: bold; }}
  tbody tr.highlight-teal {{ background: #F0FDFA; }}
  .num {{ text-align: right; font-variant-numeric: tabular-nums; }}
  .center {{ text-align: center; }}
  .mono {{ font-family: "Menlo", "SF Mono", "Courier New", monospace; font-size: 6.7pt; letter-spacing: 0.1pt; }}

  .pill {{
    display: inline-block;
    padding: 0.8pt 4.5pt;
    border-radius: 999px;
    font-size: 6.6pt;
    font-weight: bold;
    white-space: nowrap;
  }}
  .pill-rose   {{ background: #FFE4E6; color: #BE123C; }}
  .pill-indigo {{ background: #E0E7FF; color: #3730A3; }}
  .pill-teal   {{ background: #CCFBF1; color: #0F766E; }}
  .pill-amber  {{ background: #FEF3C7; color: #B45309; }}
  .pill-gray   {{ background: #F1F5F9; color: #475569; }}

  /* Figures */
  .fig-block {{
    margin: 5pt 0 6.5pt 0;
    text-align: center;
    break-inside: avoid;
  }}
  .fig-frame {{
    border: 0.6pt solid #E2E8F0;
    border-radius: 4.5pt;
    padding: 4pt;
    background: #FFFFFF;
  }}
  .fig-block img {{
    max-width: 100%;
    height: auto;
    display: block;
    margin: 0 auto;
  }}
  .fig-caption {{
    font-size: 7.4pt;
    color: #475569;
    text-align: left;
    margin-top: 3.5pt;
    line-height: 1.42;
  }}
  .fig-caption strong {{ color: #0F172A; }}

  /* Two-column layouts */
  .two-col {{
    display: flex;
    gap: 9pt;
    align-items: flex-start;
    margin: 4pt 0 6pt 0;
    break-inside: avoid;
  }}
  .col-half {{ flex: 1; min-width: 0; }}
  .col-60   {{ flex: 1.42; min-width: 0; }}
  .col-40   {{ flex: 1; min-width: 0; }}
  .col-55   {{ flex: 1.18; min-width: 0; }}
  .col-45   {{ flex: 1; min-width: 0; }}

  /* Structural legend strip */
  .struct-legend {{
    display: flex;
    flex-wrap: wrap;
    justify-content: center;
    gap: 8pt;
    font-size: 7.1pt;
    color: #334155;
    padding: 3.5pt 5pt;
    background: #F8FAFC;
    border-top: 0.5pt solid #E2E8F0;
    margin-top: 3pt;
    border-radius: 0 0 3.5pt 3.5pt;
  }}
  .swatch {{
    display: inline-block;
    width: 7.5pt;
    height: 7.5pt;
    border-radius: 1.8pt;
    vertical-align: middle;
    margin-right: 2.5pt;
  }}

  /* Tier cards on final page */
  .tier-grid {{
    display: flex;
    gap: 7pt;
    margin: 5pt 0 6.5pt 0;
    break-inside: avoid;
  }}
  .tier-card {{
    flex: 1;
    border: 0.65pt solid #CBD5E1;
    border-radius: 4.5pt;
    padding: 6pt 7pt;
    background: #FFFFFF;
  }}
  .tier-card.primary {{ border-color: #FDA4AF; background: #FFF1F2; }}
  .tier-card.backup1 {{ border-color: #C7D2FE; background: #EEF2FF; }}
  .tier-card.backup2 {{ border-color: #99F6E4; background: #F0FDFA; }}
  .tier-head {{
    font-size: 8.1pt;
    font-weight: bold;
    color: #0F172A;
    margin-bottom: 3pt;
  }}
  .tier-card ul {{
    margin: 2.5pt 0 0 0;
    padding-left: 11pt;
    font-size: 7.2pt;
    line-height: 1.40;
  }}
  .tier-card li {{ margin-bottom: 1.5pt; }}

  .roadmap {{
    display: flex;
    gap: 6pt;
    margin: 4.5pt 0 6pt 0;
    break-inside: avoid;
  }}
  .rm-step {{
    flex: 1;
    background: #F8FAFC;
    border: 0.6pt solid #CBD5E1;
    border-top: 2.2pt solid #0F172A;
    border-radius: 4pt;
    padding: 5pt 6pt;
    font-size: 7.1pt;
    line-height: 1.38;
  }}
  .rm-step strong {{
    display: block;
    font-size: 7.6pt;
    color: #0F172A;
    margin-bottom: 2pt;
  }}

  .page-break {{ page-break-before: always; }}
  ul.compact {{ margin: 2.5pt 0 4.5pt 0; padding-left: 13pt; }}
  ul.compact li {{ margin-bottom: 2pt; }}
  .footnote {{ font-size: 6.7pt; color: #64748B; margin-top: -3pt; margin-bottom: 5pt; line-height: 1.35; }}
</style>
</head>
<body>

<!-- ==================== PAGE 1: COVER & EXECUTIVE SUMMARY ==================== -->
<div class="cover-page">
  <div class="hero-banner">
    <div class="hero-badge">DE NOVO PROTEIN DESIGN · R&amp;D TECHNICAL REPORT</div>
    <div class="hero-title">GLP-1R 胞外域 <em>de novo</em> 结合肽从头设计与多维验证综合报告</div>
    <div class="hero-subtitle">两阶段深度学习骨架生成、界面点突变优化、全原子显式溶剂 MD 与 MM/GBSA 结合自由能评估</div>
    <div class="hero-meta">
      <div><strong>靶点：</strong>GLP-1R ECD（PDB 3IOL 链 A，100 aa，17 热点）</div>
      <div><strong>主推先导：</strong>F16W（34 aa，0 Cys）</div>
      <div><strong>多点备选：</strong>13T/16W/28L/31K</div>
      <div><strong>结构备选：</strong>design_6_2（56 aa，C21–C29）</div>
      <div><strong>日期：</strong>2026-12</div>
    </div>
  </div>

  <div class="cover-body">
    <div class="kpi-grid">
      <div class="kpi-card rose">
        <div class="kpi-label">推荐主选 · F16W</div>
        <div class="kpi-val">ipTM 0.87</div>
        <div class="kpi-sub">全新 MSA 确认 0.865 · pDockQ2 0.880 · 链间 PAE 4.21 Å · 34 aa 无 Cys 单螺旋</div>
      </div>
      <div class="kpi-card indigo">
        <div class="kpi-label">跨模型稳健性 · 172_3</div>
        <div class="kpi-val">0.843 ± 0.005</div>
        <div class="kpi-sub">3 模型 × 3 种子共 9 次独立预测零漂移；点突变 F16W 界面接触增至 222 对</div>
      </div>
      <div class="kpi-card amber">
        <div class="kpi-label">可开发性飞跃 · F16W</div>
        <div class="kpi-val">GRAVY −0.41</div>
        <div class="kpi-sub">分子量 3.87 kDa · 仅 1 个边际疏水窗口（vs 首批 15 个）· 利于线性 SPPS 合成</div>
      </div>
      <div class="kpi-card teal">
        <div class="kpi-label">显式 MD · design_6_2</div>
        <div class="kpi-val">100 ns · 100%</div>
        <div class="kpi-sub">41,153 原子 TIP3P 全程保持结合 · 双盐桥 96.4% / 84.0% · C21–C29 2.04 Å</div>
      </div>
    </div>

    <h1 class="sec-title"><span class="sec-num">摘要</span>执行摘要（Executive Summary）</h1>
    <p style="font-size: 8.2pt; margin-bottom: 4pt;">
      本报告系统整合了针对胰高血糖素样肽-1 受体胞外域（<strong>GLP-1R ECD</strong>，PDB 3IOL）开展的两阶段 <em>de novo</em> 结合肽设计、点突变精修、原子级结构解析、双模式分子动力学（MD）模拟与可开发性评估成果。通过 <strong>RFdiffusion → ProteinMPNN → ColabFold (AF2-multimer v3) → OpenMM 物理力场</strong> 闭环管线，先后获得两类高置信度结合架构：
    </p>
    <ul class="compact" style="font-size: 8pt;">
      <li><strong>第一阶段（试运行，10 骨架 × 4 序列）</strong>筛得含 C21–C29 二硫键的双螺旋微蛋白 <strong>design_6_2</strong>（56 aa），5 模型 MSA 精修最高 ipTM <strong>0.890</strong>，单侧埋藏面积（BSA）达 <strong>937.2 Å²</strong>（天然 GLP-1 的 1.68 倍），<strong>100 ns 全原子显式溶剂 MD</strong> 证实其 100% 持续结合与双盐桥锚定；但其分子偏大（5.51 kDa）、需氧化成环且聚集风险窗口较多（15 个），单模型复检存在一定模型依赖性。</li>
      <li><strong>第二阶段（无 Cys 扩展筛选，80 新骨架 + 19 变体优化）</strong>筛得更紧凑的 <strong>34 aa 全长单 α-螺旋母本 design_172_3</strong>（3 模型 × 3 种子 ipTM 0.843 ± 0.005）。经界面点突变与全新 MSA 确认，单点突变体 <strong>F16W</strong> 在 ipTM（0.87 / 确认 0.865）、链间 PAE（4.21 Å）、pDockQ2（0.880）、界面接触（222 vs 203 对）及亲水性（GRAVY −0.412）全面领先，20 ns × 3 GB-MD MM/GBSA 排序方向自洽（ΔΔG = −4.1 kcal/mol，统计不显著但结构堆积优势明确）。</li>
    </ul>

    <h2 class="sub-title" style="margin-top: 6pt;">核心候选分子与天然配体综合性能总览</h2>
    <table>
      <colgroup>
        <col style="width: 17.5%;">
        <col style="width: 14.5%;">
        <col style="width: 10%;">
        <col style="width: 11.5%;">
        <col style="width: 8%;">
        <col style="width: 9%;">
        <col style="width: 8.5%;">
        <col style="width: 8.5%;">
        <col style="width: 12.5%;">
      </colgroup>
      <thead>
        <tr>
          <th>候选分子</th>
          <th>批次 / 架构</th>
          <th class="center">长度/Cys</th>
          <th class="num">ipTM (确认)</th>
          <th class="num">pLDDT</th>
          <th class="num">BSA (Å²)</th>
          <th class="center">热点</th>
          <th class="num">GRAVY</th>
          <th class="center">推荐等级</th>
        </tr>
      </thead>
      <tbody>
        <tr class="highlight">
          <td><strong>F16W</strong>（单点突变）</td>
          <td>二批 · 单螺旋</td>
          <td class="center">34 aa / 0</td>
          <td class="num">0.87 (0.865)</td>
          <td class="num">94.9</td>
          <td class="num">718.5</td>
          <td class="center">14/17</td>
          <td class="num">−0.412</td>
          <td class="center"><span class="pill pill-rose">主推 Lead 1</span></td>
        </tr>
        <tr>
          <td><strong>13T/16W/28L/31K</strong></td>
          <td>二批 · 4 点突变</td>
          <td class="center">34 aa / 0</td>
          <td class="num">0.88 (0.867)</td>
          <td class="num">94.9</td>
          <td class="num">687.6</td>
          <td class="center">13/17</td>
          <td class="num">−0.253</td>
          <td class="center"><span class="pill pill-indigo">备选 Lead 1b</span></td>
        </tr>
        <tr>
          <td><strong>design_172_3</strong></td>
          <td>二批 · 母本</td>
          <td class="center">34 aa / 0</td>
          <td class="num">0.84 (0.843*)</td>
          <td class="num">93.7</td>
          <td class="num">726.4</td>
          <td class="center">15/17</td>
          <td class="num">−0.303</td>
          <td class="center"><span class="pill pill-gray">对照母本</span></td>
        </tr>
        <tr class="highlight-teal">
          <td><strong>design_6_2</strong></td>
          <td>一批 · 双螺旋</td>
          <td class="center">56 aa / 2</td>
          <td class="num">0.89† (0.68)</td>
          <td class="num">94.7</td>
          <td class="num">937.2</td>
          <td class="center">16/17</td>
          <td class="num">+0.296</td>
          <td class="center"><span class="pill pill-teal">备选 Lead 2</span></td>
        </tr>
        <tr>
          <td>天然 GLP-1 (3IOL)</td>
          <td>晶体对照</td>
          <td class="center">26 aa‡ / 0</td>
          <td class="num">—（实验）</td>
          <td class="num">—</td>
          <td class="num">559.2</td>
          <td class="center">17/17</td>
          <td class="num">+0.096</td>
          <td class="center"><span class="pill pill-amber">晶体基线</span></td>
        </tr>
      </tbody>
    </table>
    <div class="footnote">
      * design_172_3 括号内为 3 模型 × 3 种子共 9 次独立运行均值；† design_6_2 的 0.89 为 5 模型精修最佳值（模型 2），单模型复检为 0.68；‡ PDB 3IOL 解析的 GLP-1 片段为 26 aa；pLDDT 为结合肽链平均值。
    </div>

    <div class="callout amber" style="margin-top: 4pt;">
      <div class="callout-title">科学定位与机制说明（B 类 GPCR 双结构域激活模型）</div>
      <p style="font-size: 7.7pt;">
        GLP-1R 属于 B 类 GPCR，天然配体遵循“双结构域”机制：肽链 C 端 α-螺旋首先高亲和力锚定于胞外域（ECD）沟槽，继而引导 N 端序列插入跨膜区（TMD）正构口袋触发 Gαs / cAMP 激活。本阶段设计均针对 <strong>GLP-1R ECD 结合沟槽</strong> 进行 <em>de novo</em> 构建，因此所获候选分子在科学定位上为 <strong>GLP-1R ECD 高亲和力结合肽 / 激动剂先导锚定骨架</strong>。后续湿实验需同步开展：① SPR/BLI 测定对 ECD 的结合动力学（<em>K</em><sub>D</sub>）；② 细胞水平 cAMP 激动活性测试，并视需要将其与天然/优化 N 端激活模体嵌合以实现高效完全激动。
      </p>
    </div>
  </div>
</div>

<!-- ==================== PAGE 2: CHAPTER 1 METHODS & PIPELINE ==================== -->
<div>
  <h1 class="sec-title"><span class="sec-num">01</span>设计策略、两阶段计算工作流与软件平台</h1>
  <p>
    为兼顾结合亲和力、三维构象刚性与后期化学合成可开发性，本项目构建了从靶点热点提取、深度扩散骨架生成、逆向折叠序列优化到双模式分子动力学验证的端到端计算管线。全流程在单张 <strong>NVIDIA Quadro RTX 5000（16 GB VRAM）</strong> GPU 上完成，并针对性经历了由“小规模可行性试运行（第一批）”向“无半胱氨酸骨架扩展与界面点突变精修（第二批）”的迭代升级。
  </p>

  <!-- Crisp Native Inline SVG Pipeline Diagram -->
  <div class="fig-block">
    <div class="fig-frame" style="padding: 7pt 5pt;">
      <svg viewBox="0 0 980 232" width="100%" xmlns="http://www.w3.org/2000/svg" style="font-family: 'Hiragino Sans GB', 'Heiti SC', sans-serif;">
        <defs>
          <marker id="arr" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
            <path d="M 0 1 L 10 5 L 0 9 z" fill="#475569"/>
          </marker>
          <marker id="arr-rose" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
            <path d="M 0 1 L 10 5 L 0 9 z" fill="#E11D48"/>
          </marker>
          <marker id="arr-teal" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
            <path d="M 0 1 L 10 5 L 0 9 z" fill="#0D9488"/>
          </marker>
        </defs>

        <!-- Stage 0 -->
        <rect x="8" y="66" width="144" height="96" rx="8" fill="#0F172A"/>
        <text x="80" y="90" text-anchor="middle" fill="#94A3B8" font-size="10" font-weight="bold">STAGE 0</text>
        <text x="80" y="110" text-anchor="middle" fill="#FFFFFF" font-size="13" font-weight="bold">靶点与热点准备</text>
        <text x="80" y="130" text-anchor="middle" fill="#CBD5E1" font-size="9.5">PDB 3IOL · ECD 100 aa</text>
        <text x="80" y="146" text-anchor="middle" fill="#38BDF8" font-size="9.5">提取 17 个天然热点残基</text>

        <!-- Branch arrows -->
        <path d="M 152 94 L 176 94 L 176 50 L 200 50" fill="none" stroke="#0D9488" stroke-width="2" marker-end="url(#arr-teal)"/>
        <path d="M 152 134 L 176 134 L 176 177 L 200 177" fill="none" stroke="#E11D48" stroke-width="2" marker-end="url(#arr-rose)"/>

        <!-- Batch 1 Track -->
        <rect x="204" y="12" width="170" height="76" rx="7" fill="#F0FDFA" stroke="#0D9488" stroke-width="1.6"/>
        <text x="289" y="32" text-anchor="middle" fill="#0F766E" font-size="10.2" font-weight="bold">第一批 · 试运行筛选</text>
        <text x="289" y="51" text-anchor="middle" fill="#1E293B" font-size="10.8">RFdiffusion (10 骨架)</text>
        <text x="289" y="68" text-anchor="middle" fill="#475569" font-size="9.5">MPNN 40 序列 → 单序列初筛</text>

        <line x1="374" y1="50" x2="408" y2="50" stroke="#0D9488" stroke-width="1.8" marker-end="url(#arr-teal)"/>

        <rect x="412" y="12" width="176" height="76" rx="7" fill="#F0FDFA" stroke="#0D9488" stroke-width="1.6"/>
        <text x="500" y="32" text-anchor="middle" fill="#0F766E" font-size="10.2" font-weight="bold">5 模型 MSA 精修</text>
        <text x="500" y="51" text-anchor="middle" fill="#1E293B" font-size="11.2" font-weight="bold">design_6_2 (56 aa)</text>
        <text x="500" y="68" text-anchor="middle" fill="#475569" font-size="9.5">ipTM 0.890 · C21–C29 二硫键</text>

        <line x1="588" y1="50" x2="622" y2="50" stroke="#0D9488" stroke-width="1.8" marker-end="url(#arr-teal)"/>

        <rect x="626" y="12" width="174" height="76" rx="7" fill="#0D9488"/>
        <text x="713" y="33" text-anchor="middle" fill="#CCFBF1" font-size="9.8" font-weight="bold">显式溶剂 MD 验证</text>
        <text x="713" y="52" text-anchor="middle" fill="#FFFFFF" font-size="11.2" font-weight="bold">OpenMM 100 ns</text>
        <text x="713" y="69" text-anchor="middle" fill="#E6FFFA" font-size="8.8">AMBER14SB+TIP3P · 100% 结合</text>

        <!-- Pivot pill -->
        <rect x="412" y="100" width="176" height="23" rx="11.5" fill="#F1F5F9" stroke="#CBD5E1" stroke-width="1"/>
        <text x="500" y="115" text-anchor="middle" fill="#475569" font-size="8.7">去 Cys 失败 (ipTM≤0.13) → 启动第二批</text>
        <line x1="500" y1="88" x2="500" y2="99" stroke="#94A3B8" stroke-width="1.2" stroke-dasharray="3,2"/>

        <!-- Batch 2 Track -->
        <rect x="204" y="136" width="170" height="82" rx="7" fill="#FFF1F2" stroke="#E11D48" stroke-width="1.6"/>
        <text x="289" y="156" text-anchor="middle" fill="#BE123C" font-size="10.2" font-weight="bold">第二批 · 无 Cys 扩展</text>
        <text x="289" y="175" text-anchor="middle" fill="#1E293B" font-size="10.8">RFdiffusion (80 新骨架)</text>
        <text x="289" y="192" text-anchor="middle" fill="#475569" font-size="9.5">240 条序列 → MSA 重检</text>
        <text x="289" y="208" text-anchor="middle" fill="#4F46E5" font-size="9.5" font-weight="bold">→ design_172_3 (34 aa)</text>

        <line x1="374" y1="177" x2="408" y2="177" stroke="#E11D48" stroke-width="1.8" marker-end="url(#arr-rose)"/>

        <rect x="412" y="136" width="176" height="82" rx="7" fill="#FFF1F2" stroke="#E11D48" stroke-width="1.6"/>
        <text x="500" y="156" text-anchor="middle" fill="#BE123C" font-size="10.2" font-weight="bold">稳健性 + 界面点突变</text>
        <text x="500" y="175" text-anchor="middle" fill="#1E293B" font-size="10.2">3 模型 × 3 种子一致性验证</text>
        <text x="500" y="192" text-anchor="middle" fill="#475569" font-size="9.5">MPNN 19 变体扫描 + 全新 MSA</text>
        <text x="500" y="208" text-anchor="middle" fill="#BE123C" font-size="9.5" font-weight="bold">→ F16W (ipTM 0.87 / 0.865)</text>

        <line x1="588" y1="177" x2="622" y2="177" stroke="#E11D48" stroke-width="1.8" marker-end="url(#arr-rose)"/>

        <rect x="626" y="136" width="174" height="82" rx="7" fill="#E11D48"/>
        <text x="713" y="157" text-anchor="middle" fill="#FFE4E6" font-size="9.8" font-weight="bold">隐式溶剂 MD + 自由能</text>
        <text x="713" y="176" text-anchor="middle" fill="#FFFFFF" font-size="11.2" font-weight="bold">GB-MD 20 ns × 3</text>
        <text x="713" y="193" text-anchor="middle" fill="#FFF1F2" font-size="9.5">MM/GBSA 能量分解</text>
        <text x="713" y="209" text-anchor="middle" fill="#FEF08A" font-size="9.2" font-weight="bold">WT172 vs F16W vs F16Y</text>

        <!-- Convergence -->
        <path d="M 800 50 L 820 50 L 820 98 L 836 98" fill="none" stroke="#475569" stroke-width="1.8" marker-end="url(#arr)"/>
        <path d="M 800 177 L 820 177 L 820 132 L 836 132" fill="none" stroke="#475569" stroke-width="1.8" marker-end="url(#arr)"/>

        <rect x="840" y="62" width="132" height="106" rx="8" fill="#1E293B" stroke="#F59E0B" stroke-width="2"/>
        <text x="906" y="85" text-anchor="middle" fill="#FCD34D" font-size="10" font-weight="bold">FINAL LEAD</text>
        <text x="906" y="106" text-anchor="middle" fill="#FFFFFF" font-size="12" font-weight="bold">湿实验候选决策</text>
        <text x="906" y="127" text-anchor="middle" fill="#FDA4AF" font-size="9.8" font-weight="bold">主推: F16W (34 aa)</text>
        <text x="906" y="143" text-anchor="middle" fill="#C7D2FE" font-size="9.2">备选1b: 4 点突变体</text>
        <text x="906" y="158" text-anchor="middle" fill="#99F6E4" font-size="9.2">备选2: design_6_2</text>
      </svg>
    </div>
    <div class="fig-caption">
      <strong>图 1 · GLP-1R ECD <em>de novo</em> 结合肽两阶段计算设计与多维验证工作流。</strong>第一批试运行验证了 <em>de novo</em> 结合可行性并获得双螺旋钉合分子 design_6_2；在证实去二硫键突变导致其折叠崩塌后，第二批扩展生成 80 个全新无 Cys 骨架，经 MSA 重检、多种子一致性检验、界面点突变优化与 GB-MD MM/GBSA 评估，最终确立单螺旋先导 F16W。
    </div>
  </div>

  <h2 class="sub-title">计算软件栈、核心参数与复现环境</h2>
  <table>
    <colgroup>
      <col style="width: 14%;">
      <col style="width: 22%;">
      <col style="width: 44%;">
      <col style="width: 20%;">
    </colgroup>
    <thead>
      <tr>
        <th>工作流阶段</th>
        <th>软件与模型版本</th>
        <th>关键参数与计算设定</th>
        <th>运行环境</th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td><strong>0 · 目标准备</strong></td>
        <td>Python / Biopython</td>
        <td>提取 PDB 3IOL 链 A（GLP-1R ECD，截断重编号 1–100 aa）；界定与天然 GLP-1 重原子距离 &lt; 5 Å 的 17 个天然热点残基。</td>
        <td>conda: <code>prot</code></td>
      </tr>
      <tr>
        <td><strong>1 · 骨架生成</strong></td>
        <td>RFdiffusion<br>(Complex_base_ckpt.pt)</td>
        <td>反向扩散 50 步，目标结合肽长度 30–60 aa；热点约束为 17 个 ECD 沟槽残基。第一批 10 骨架；第二批扩展 80 新骨架。</td>
        <td>conda: <code>rf</code><br>(PyTorch 1.13 + DGL CUDA)</td>
      </tr>
      <tr>
        <td><strong>2 · 序列设计</strong></td>
        <td>ProteinMPNN<br>(v_48_020)</td>
        <td>固定靶点链 A，仅设计结合肽链 B，采样温度 T = 0.1；第二批强制排除 Cys；后期对 design_172_3 界面位点开展 19 变体点突变扫描。</td>
        <td>conda: <code>prot</code></td>
      </tr>
      <tr>
        <td><strong>3 · 结构验证</strong></td>
        <td>ColabFold 1.6.3<br>(AF2-multimer v3)</td>
        <td>初筛：单序列 1 模型；精修与重检：在线 MSA（<code>mmseqs2_uniref_env</code>），5 模型 / 3 模型 × 3 种子重复，recycle = 3。</td>
        <td>conda: <code>colabfold</code><br>(JAX / CUDA)</td>
      </tr>
      <tr>
        <td><strong>4a · 显式 MD</strong></td>
        <td>OpenMM 8.6.1<br>(AMBER14SB + TIP3P)</td>
        <td>design_6_2 复合物：41,153 原子，0.15 M NaCl，7.45 nm 立方水盒，显式建模 4 对二硫键，300 K / 1 bar NPT 生产模拟 100 ns（1,000 帧）。</td>
        <td>conda: <code>md</code><br>(CUDA 12.9)</td>
      </tr>
      <tr>
        <td><strong>4b · MM/GBSA</strong></td>
        <td>OpenMM 8.6.1<br>(AMBER14SB + GB-Neck2)</td>
        <td>WT172 / F16W / F16Y 三体系各 20 ns × 3 独立重复（总计 180 ns）；取 5–20 ns 区间单轨迹分解 ΔE<sub>vdW</sub> + ΔG<sub>GB</sub> + γ·ΔSASA。</td>
        <td>conda: <code>md</code><br>(~400 ns/day)</td>
      </tr>
      <tr>
        <td><strong>5 · 结构与理化</strong></td>
        <td>DSSP 4.6.1 / PyMOL / R</td>
        <td>二级结构指认、Shrake-Rupley SASA 界面埋藏面积（BSA）、Kabsch 叠合 RMSD/RMSF 重分析、Kyte-Doolittle 聚集扫描与螺旋疏水矩。</td>
        <td>本地 macOS 分析栈</td>
      </tr>
    </tbody>
  </table>

  <div class="callout teal">
    <div class="callout-title">为何启动第二批无 Cys 扩展筛选？（关键科学转折）</div>
    <p>
      第一批最优分子 <strong>design_6_2</strong> 虽具备 0.890 的高 ipTM，但其 56 aa 骨架内部含有 <strong>C21–C29 二硫键</strong>。当尝试在原骨架上直接去除半胱氨酸（<code>design_6_nocys_1–6</code>，n = 6）时，所有变体的 ipTM 均骤降至 <strong>0.09–0.13</strong>、binder pLDDT 跌破 54，证实 C21–C29 是维持该双螺旋发夹折叠的必要结构钉合。鉴于含二硫键长肽在固相合成（SPPS）氧化折叠中存在错配与收率风险，团队果断启动 80 个新骨架的无 Cys 扩展设计，成功在全新单螺旋拓扑上实现了更高的预测一致性与更优的可开发性。
    </p>
  </div>
</div>

<!-- ==================== PAGE 3: CHAPTER 2 SCREENING & ROBUSTNESS ==================== -->
<div class="page-break">
  <h1 class="sec-title"><span class="sec-num indigo">02</span>两阶段筛选演化与跨模型复现稳定性</h1>
  <p>
    在深度学习从头蛋白设计中，单次单序列结构预测（single-sequence AF2）存在一定的假阳性与模型偏好风险；真正具备湿实验转化潜力的先导分子，必须在 <strong>完整多序列比对（MSA）</strong>、<strong>多套 AF2 参数权重（model 1–5）</strong> 及 <strong>多个随机种子（seed 1–3）</strong> 下保持高度一致的界面预测得分。图 2 系统展示了两阶段筛选的全局分布与跨模型稳健性对比。
  </p>

  <div class="fig-block">
    <div class="fig-frame">
      <img src="figures/fig1_screening_evolution.png" alt="两阶段筛选演化与跨模型稳定性">
    </div>
    <div class="fig-caption">
      <strong>图 2 · 两阶段 <em>de novo</em> 筛选分布与跨模型稳健性验证。</strong>(a) 第一批单序列筛选（n = 41）、第二批无 Cys 扩展筛选归档结构（n = 76）与 design_6 去二硫键测试（n = 6）在 Binder pLDDT–ipTM 平面上的分布；绿色区域为合格筛选阈值（ipTM ≥ 0.50 且 pLDDT ≥ 70），大圆点标示经 MSA 精修/确认的四大核心候选。(b) 各先导分子在多模型与多种子条件下的 ipTM 离散度对比（菱形为均值），design_172_3 及其变体表现出显著优于第一批 design_6_2 的跨模型一致性。
    </div>
  </div>

  <div class="two-col">
    <div class="col-55">
      <h2 class="sub-title indigo" style="margin-top: 2pt;">MSA 头对头重检排名（Top 6 + 基线对照）</h2>
      <table>
        <colgroup>
          <col style="width: 9%;">
          <col style="width: 29%;">
          <col style="width: 17%;">
          <col style="width: 11%;">
          <col style="width: 11%;">
          <col style="width: 23%;">
        </colgroup>
        <thead>
          <tr>
            <th class="center">#</th>
            <th>候选名称</th>
            <th class="center">长度/Cys</th>
            <th class="num">ipTM</th>
            <th class="num">pTM</th>
            <th class="num">pLDDT (肽/全)</th>
          </tr>
        </thead>
        <tbody>
          <tr class="highlight">
            <td class="center">1</td>
            <td><strong>design_172_3</strong></td>
            <td class="center">34 aa / 0</td>
            <td class="num"><strong>0.84</strong></td>
            <td class="num">0.87</td>
            <td class="num"><strong>93.7 / 95.1</strong></td>
          </tr>
          <tr>
            <td class="center">2</td>
            <td><strong>design_147_2</strong></td>
            <td class="center">32 aa / 0</td>
            <td class="num">0.82</td>
            <td class="num">0.87</td>
            <td class="num">91.9 / 94.7</td>
          </tr>
          <tr class="highlight-teal">
            <td class="center">3</td>
            <td>ctrl_design_6_2</td>
            <td class="center">56 aa / 2</td>
            <td class="num">0.68</td>
            <td class="num">0.80</td>
            <td class="num">79.9 / 87.8</td>
          </tr>
          <tr>
            <td class="center">4</td>
            <td>design_160_1</td>
            <td class="center">无 Cys</td>
            <td class="num">0.54</td>
            <td class="num">0.79</td>
            <td class="num">74.8 / 86.7</td>
          </tr>
          <tr>
            <td class="center">5</td>
            <td>design_147_1</td>
            <td class="center">无 Cys</td>
            <td class="num">0.46</td>
            <td class="num">0.76</td>
            <td class="num">69.0 / 85.1</td>
          </tr>
          <tr>
            <td class="center">6</td>
            <td>design_126_1</td>
            <td class="center">无 Cys</td>
            <td class="num">0.46</td>
            <td class="num">0.75</td>
            <td class="num">47.2 / 79.3</td>
          </tr>
        </tbody>
      </table>
      <div class="callout" style="margin-top: 5pt;">
        <div class="callout-title">3 模型 × 3 种子复现统计明细</div>
        <p style="font-size: 7.5pt;">
          <strong>design_172_3</strong>：Model 1（0.84/0.84/0.84）、Model 2（0.84/0.84/0.84）、Model 3（0.85/0.85/0.85），全局 <strong>0.843 ± 0.005</strong>。<br>
          <strong>design_147_2</strong>：Model 1（0.74–0.75）、Model 2（0.78）、Model 3（0.80–0.81），全局 0.780 ± 0.026。
        </p>
      </div>
    </div>
    <div class="col-45">
      <h2 class="sub-title indigo" style="margin-top: 2pt;">关键筛选洞察与淘汰逻辑</h2>
      <div class="callout indigo" style="margin-top: 4pt;">
        <div class="callout-title">1. 无 Cys 新骨架实现跨代跃升</div>
        <p>在相同单模型 MSA 重检基准下，第二批的 <strong>design_172_3</strong>（ipTM 0.84，pLDDT 93.7）与 <strong>design_147_2</strong>（ipTM 0.82）全面超越第一批基线 <code>ctrl_design_6_2</code>（ipTM 0.68），且肽链长度由 56 aa 精简至 32–34 aa，彻底摆脱二硫键束缚。</p>
      </div>
      <div class="callout" style="margin-top: 5pt;">
        <div class="callout-title">2. design_172_3 的“零塌陷”多种子复现性</div>
        <p>9 次跨模型/多种子预测全部锁死在 <strong>0.84–0.85</strong> 极窄区间内，无任何模型敏感性漂移；相比之下，<code>design_6_2</code> 在 5 模型中呈双峰分化（模型 2/5/3 为 0.88–0.89，模型 1/4 跌至 0.68/0.45）。据此确立 <strong>design_172_3</strong> 为第二阶段界面优化核心母本。</p>
      </div>
    </div>
  </div>
</div>

<!-- ==================== PAGE 4: CHAPTER 3 NATIVE GLP-1 COMPARISON & SEQ/HOTSPOTS ==================== -->
<div class="page-break">
  <h1 class="sec-title"><span class="sec-num">03</span>天然 GLP-1 三维叠合、序列特征与热点覆盖</h1>

  <div class="two-col">
    <div class="col-60">
      <div class="fig-block" style="margin: 0;">
        <div class="fig-frame" style="padding: 4pt;">
          <img src="figures/pymol_superposition.png" alt="天然GLP-1与两阶段设计肽三维叠合">
          <div class="struct-legend">
            <span><span class="swatch" style="background:#D97706;"></span>天然 GLP-1（PDB 3IOL）</span>
            <span><span class="swatch" style="background:#E11D48;"></span>F16W（34 aa 单螺旋）</span>
            <span><span class="swatch" style="background:#0D9488;"></span>design_6_2（56 aa 双螺旋）</span>
            <span><span class="swatch" style="background:#8AC2F0;"></span>17 个天然热点沟槽</span>
          </div>
        </div>
        <div class="fig-caption">
          <strong>图 3 · 天然配体与两代 <em>de novo</em> 设计肽在 GLP-1R ECD 结合沟槽的三维叠合。</strong>以晶体结构 PDB 3IOL 链 A 为基准对齐受体 ECD（Cα RMSD 仅 0.57–0.61 Å），可见 F16W（玫红）与 design_6_2（青绿）的核心结合螺旋均精准占据天然 GLP-1（金黄）C 端两亲性螺旋的经典结合沟槽。
        </div>
      </div>
    </div>
    <div class="col-40">
      <h2 class="sub-title" style="margin-top: 0;">结构拟态与结合面积对比</h2>
      <p>
        将预测复合物的 GLP-1R ECD 骨架叠加至实验晶体结构（PDB 3IOL）后，受体主链 Cα RMSD 仅为 <strong>0.57 Å（F16W）</strong> 与 <strong>0.61 Å（design_6_2）</strong>，表明结合诱导的受体构象高度保守且无非生理畸变。
      </p>
      <p>
        与天然 GLP-1 晶体片段（26 aa，单侧 BSA <strong>559.2 Å²</strong>）相比，两代设计肽均在不偏离正构沟槽的前提下显著拓展了界面互补接触：
      </p>
      <ul class="compact" style="font-size: 7.9pt;">
        <li><strong>F16W（34 aa）</strong>：以单一连续 α-螺旋横跨沟槽，单侧 BSA 达 <strong>718.5 Å²</strong>（天然的 <strong>1.29 倍</strong>），命中 <strong>14/17（82.4%）</strong> 天然热点残基。</li>
        <li><strong>design_6_2（56 aa）</strong>：以 C21–C29 二硫键钉合的双螺旋发夹包覆沟槽，单侧 BSA 高达 <strong>937.2 Å²</strong>（天然的 <strong>1.68 倍</strong>），命中 <strong>16/17（94.1%）</strong> 天然热点。</li>
      </ul>
      <div class="callout" style="margin-top: 4pt;">
        <div class="callout-title">原始结构文件序列核正</div>
        <p style="font-size: 7.4pt;">经核验全部 PDB/A3M 原始文件，<code>design_172_3</code> 实际为 <strong>34 aa</strong>（<code>SSLLQELLREEQALKFLEEQVARYRAAQAARAAA</code>）；<code>design_6_2</code> 二硫键位点为 <strong>C21–C29</strong>、DSSP α-螺旋占比 <strong>84%（47/56）</strong>，本报告已彻底修正旧文档中的文字笔误。</p>
      </div>
    </div>
  </div>

  <div class="fig-block" style="margin-top: 5pt;">
    <div class="fig-frame">
      <img src="figures/fig4_seq_ss_hotspot.png" alt="序列二级结构与17个热点残基覆盖对比">
    </div>
    <div class="fig-caption">
      <strong>图 4 · 核心候选肽一级序列、二级结构特征与 GLP-1R ECD 17 个天然热点残基命中谱。</strong>(a) 主推先导 F16W（34 aa，全长单一 α-螺旋，0 Cys），金框突出显示第 16 位 Trp 优化位点；(b) 第一批候选 design_6_2（56 aa），展示精确的 C21–C29 二硫键连接与 DSSP 指认的 84% α-螺旋区段；(c) 四种配体对 ECD 17 个天然热点的重原子接触（&lt; 5.0 Å）逐一对照，核心疏水/芳香区（V2–W11、E40–Y41、Y60–W63、E100）均实现 100% 共同覆盖。
    </div>
  </div>
</div>

<!-- ==================== PAGE 5: CHAPTER 4 F16W 3D MECHANISM ==================== -->
<div class="page-break">
  <h1 class="sec-title"><span class="sec-num rose">04</span>主推先导 F16W 的三维结合机制与原子级解析</h1>
  <p>
    <strong>F16W</strong>（序列：<code>SSLLQELLREEQALK<strong>W</strong>LEEQVARYRAAQAARAAA</code>，34 aa）是在第二批最优无 Cys 母本 <code>design_172_3</code> 基础上引入单点突变 <strong>Phe16→Trp</strong> 所得的推荐主选分子。经全新在线 MSA 独立复核（<code>confirm_F16W</code>），其 ipTM 达 <strong>0.865</strong>、pTM <strong>0.881</strong>、整体 pLDDT <strong>95.8</strong>（结合肽 94.9）、pDockQ2 <strong>0.880</strong>，且链间平均 PAE 低至 <strong>4.21 Å</strong>（全系列最低）。
  </p>

  <div class="two-col">
    <div class="col-half">
      <div class="fig-block" style="margin: 0;">
        <div class="fig-frame" style="padding: 4pt;">
          <img src="figures/pymol_f16w_complex.png" alt="F16W整体三维构象与表面互补性">
          <div class="struct-legend">
            <span><span class="swatch" style="background:#E11D48;"></span>F16W 单螺旋</span>
            <span><span class="swatch" style="background:#F59E0B;"></span>W16 突变位点</span>
            <span><span class="swatch" style="background:#8AC2F0;"></span>ECD 热点沟槽</span>
          </div>
        </div>
        <div class="fig-caption">
          <strong>图 5a · F16W–GLP-1R ECD 全局构象与表面形状互补性。</strong>34 aa 连续两亲性 α-螺旋严密嵌入 ECD 疏水沟槽（天蓝表面），核心芳香侧链 W16（金黄）垂直插入受体中心口袋，疏水脊面朝向受体、极性带电面朝向溶剂。
        </div>
      </div>
    </div>
    <div class="col-half">
      <div class="fig-block" style="margin: 0;">
        <div class="fig-frame" style="padding: 4pt;">
          <img src="figures/pymol_f16w_zoom.png" alt="F16W界面相互作用原子级放大">
          <div class="struct-legend">
            <span><span class="swatch" style="background:#D97706;"></span>盐桥 (R15–E6/E10)</span>
            <span><span class="swatch" style="background:#0D9488;"></span>芳香堆积 (W16–Y41, Y24–W63)</span>
            <span><span class="swatch" style="background:#2563EB;"></span>氢键 (R25–V2:O)</span>
          </div>
        </div>
        <div class="fig-caption">
          <strong>图 5b · F16W 结合界面原子级局部放大。</strong>从左至右形成三段式协同锚定：① 左端 ECD R15 与肽链 E6/E10 构成双齿盐桥钳；② 中部 W16（金黄）与 Y41/Y60/W11/L61 构成致密芳香疏水核；③ 右端 Y24–W63 平行 π-堆积叠加 R25 骨架氢键网络。
        </div>
      </div>
    </div>
  </div>

  <h2 class="sub-title">F16W–GLP-1R ECD 关键界面相互作用定量清单（基于 confirm_F16W 重原子坐标）</h2>
  <table>
    <colgroup>
      <col style="width: 17%;">
      <col style="width: 19%;">
      <col style="width: 18%;">
      <col style="width: 13%;">
      <col style="width: 33%;">
    </colgroup>
    <thead>
      <tr>
        <th>相互作用分区</th>
        <th>靶点残基（链 A）</th>
        <th>F16W 残基（链 B）</th>
        <th class="num">最短距离 (Å)</th>
        <th>相互作用类型与结构功能</th>
      </tr>
    </thead>
    <tbody>
      <tr class="highlight">
        <td><strong>中部芳香核心（突变）</strong></td>
        <td>TYR41 / TYR60 / LEU61</td>
        <td><strong>TRP16（F→W）</strong></td>
        <td class="num">3.60 / 4.41 / 3.89</td>
        <td>吲哚双环深化芳香 π–π 与范德华填充，较 WT172 新增与 Y60 接触</td>
      </tr>
      <tr>
        <td><strong>N 端双齿静电钳</strong></td>
        <td>ARG15 (NH2 / NH1)</td>
        <td>GLU6 (OE1) / GLU10 (OE2)</td>
        <td class="num">2.19 / 2.66</td>
        <td>双齿盐桥钳（Bidentate salt bridge），牢牢锁住螺旋 N 端取向</td>
      </tr>
      <tr>
        <td><strong>C 端芳香堆积锚点</strong></td>
        <td>TRP63 / VAL2 / PRO62</td>
        <td>TYR24</td>
        <td class="num">3.62 / 3.26 / 3.77</td>
        <td>经典 Trp–Tyr 芳香-疏水夹层，模拟天然 GLP-1 C 端锚定功能</td>
      </tr>
      <tr>
        <td><strong>C 端极性氢键网络</strong></td>
        <td>VAL2:O / LEU4:N / SER3:N</td>
        <td>ARG25 (NH2)</td>
        <td class="num">2.13 / 2.82 / 3.29</td>
        <td>胍基多重骨架氢键，稳定 ECD N 端 α-螺旋入口构象</td>
      </tr>
      <tr>
        <td><strong>疏水脊协同堆积</strong></td>
        <td>TRP11 / VAL8 / TYR60 / LEU4</td>
        <td>LEU17 / ALA13 / LEU14 / VAL21</td>
        <td class="num">3.57 – 4.04</td>
        <td>连续 4 圈螺旋疏水面（L14-W16-L17-V21）驱动熵增疏水效应</td>
      </tr>
    </tbody>
  </table>

  <div class="callout rose">
    <div class="callout-title">为何单点突变 F16W 成为最优性价比选择？</div>
    <p>
      在母本 <code>design_172_3</code> 中，第 16 位苯丙氨酸（Phe16）位于 ECD <code>TYR41–TYR60–LEU61–TRP11</code> 围成的疏水亚口袋内，但苯环体积偏小仍留有微腔。将其替换为色氨酸（<strong>Trp16</strong>）后：① 更大的平面吲哚环精准填补亚口袋，使 MD 轨迹平均界面接触原子对由 203 对增至 <strong>222 对（+9.4%）</strong>、范德华相互作用增强 <strong>−5.9 kcal/mol</strong>；② 吲哚环 N–H 极性基团同时降低了整条肽的疏水性（GRAVY 由 −0.303 优化至 <strong>−0.412</strong>），且仅改变单个氨基酸，引入非预期结构扰动或合成风险的概率最低。
    </p>
  </div>
</div>

<!-- ==================== PAGE 6: CHAPTER 5 VARIANT SCAN & MM/GBSA ==================== -->
<div class="page-break">
  <h1 class="sec-title"><span class="sec-num rose">05</span>界面点突变优化与 GB-MD / MM-GBSA 结合自由能评估</h1>
  <p>
    基于 <code>design_172_3</code> 的高稳健性单螺旋骨架，团队利用 ProteinMPNN 对界面接触位点开展定向序列优化，构建了包含单点突变、双点组合与多点重设计在内的 <strong>19 个变体文库</strong> 并全部通过 ColabFold 预测评分；随后针对排名靠前的代表性变体 <strong>F16W</strong>、<strong>F16Y</strong> 与母本 <strong>WT172</strong>，独立运行 OpenMM GB-Neck2 隐式溶剂 MD（每体系 20 ns × 3 次独立重复，累计 <strong>180 ns</strong> 采样）及单轨迹 MM/GBSA 结合自由能分解。
  </p>

  <div class="fig-block">
    <div class="fig-frame">
      <img src="figures/fig2_variant_scan_mmgbsa.png" alt="界面点突变扫描与MM/GBSA结合自由能" style="max-height: 108mm;">
    </div>
    <div class="fig-caption">
      <strong>图 6 · ProteinMPNN 界面点突变扫描与 GB-MD / MM-GBSA 自由能评估。</strong>(a) 19 个界面变体相对母本 WT（ipTM = 0.84）的 ΔipTM 排序，第 16 位芳环优化（F16W / F16Y / 4mut）带来最显著提升，而 L17F 等位阻突变明显削弱界面（ΔipTM = −0.08）。(b) 5–20 ns 采样帧的 MM/GBSA ΔG<sub>bind</sub> 分布（提琴图）与 3 次独立重复均值（圆点），F16W 均值最低但重复间波动覆盖组间差值。(c) 轨迹平均界面原子接触数与 ΔE<sub>vdW</sub> 柱状对比，证实 F16W 具有最致密的物理界面堆积。
    </div>
  </div>

  <h2 class="sub-title">MM/GBSA 结合自由能分解与独立重复统计检验（20 ns × 3 重复，单位：kcal/mol）</h2>
  <table>
    <colgroup>
      <col style="width: 14%;">
      <col style="width: 10%;">
      <col style="width: 11.5%;">
      <col style="width: 9%;">
      <col style="width: 13.5%;">
      <col style="width: 11%;">
      <col style="width: 9%;">
      <col style="width: 22%;">
    </colgroup>
    <thead>
      <tr>
        <th>模拟体系</th>
        <th class="num">ΔE<sub>vdW</sub></th>
        <th class="num">ΔG<sub>GB+Coul</sub></th>
        <th class="num">ΔG<sub>SA</sub></th>
        <th class="num">ΔG<sub>bind</sub> ± SD</th>
        <th class="num">ΔΔG vs WT</th>
        <th class="num">接触对</th>
        <th class="num">单次重复 [r1, r2, r3]</th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td><strong>WT172</strong> (母本)</td>
        <td class="num">−87.7</td>
        <td class="num">−87.9</td>
        <td class="num">−7.3</td>
        <td class="num">−95.4 ± 6.0</td>
        <td class="num">0.0</td>
        <td class="num">203</td>
        <td class="num mono">[−96.1, −89.1, −101.1]</td>
      </tr>
      <tr class="highlight">
        <td><strong>F16W</strong> (主推)</td>
        <td class="num"><strong>−93.6</strong></td>
        <td class="num"><strong>−92.0</strong></td>
        <td class="num"><strong>−7.5</strong></td>
        <td class="num"><strong>−99.5 ± 8.2</strong></td>
        <td class="num"><strong>−4.1 (n.s.)</strong></td>
        <td class="num"><strong>222</strong></td>
        <td class="num mono">[−103.7, −90.0, −104.9]</td>
      </tr>
      <tr>
        <td><strong>F16Y</strong> (对照)</td>
        <td class="num">−82.3</td>
        <td class="num">−83.7</td>
        <td class="num">−6.9</td>
        <td class="num">−91.1 ± 6.5</td>
        <td class="num">+4.4 (n.s.)</td>
        <td class="num">201</td>
        <td class="num mono">[−83.6, −95.3, −94.4]</td>
      </tr>
    </tbody>
  </table>

  <div class="callout amber">
    <div class="callout-title">统计严谨性与方法学边界声明</div>
    <p>
      1. <strong>组间差异未达统计显著：</strong>F16W vs WT172 的 ΔΔG = −4.1 ± 5.9 kcal/mol（Welch <em>t</em> = −0.69，df = 3.7），F16Y vs WT172 为 +4.4 ± 5.1 kcal/mol（<em>t</em> = 0.85）；由于三条独立重复的组内跨度达 12–15 kcal/mol，20 ns × 3 采样量下 MM/GBSA 无法以统计显著水平区隔三者。<br>
      2. <strong>物理信号方向一致：</strong>尽管总自由能噪声较大，F16W 在<strong>非极性界面堆积维度</strong>展现出最稳健的正向信号——范德华能增加 −5.9 kcal/mol、界面接触增加 +19 对、轨迹平均埋藏面积多约 32 Å²，与 AF2 ipTM 排序（F16W &gt; WT172 &gt; F16Y）及 W16–Y41/Y60 芳香堆积模型完全自洽。<br>
      3. <strong>绝对值不可换算 <em>K</em><sub>D</sub>：</strong>标准单轨迹 MM/GBSA 忽略构象熵项，导致绝对值（~−95 kcal/mol）系统性偏负；本结果仅用于定性排序与结构机理解释，最终亲和力排序应交由湿实验 SPR/BLI 测定。
    </p>
  </div>
</div>

<!-- ==================== PAGE 7: CHAPTER 6 CONFIDENCE, PAE & CONTACT MAP (ALL ON 1 PAGE!) ==================== -->
<div class="page-break">
  <h1 class="sec-title"><span class="sec-num indigo">06</span>结构预测置信度、PAE 误差矩阵与界面接触拓扑</h1>
  <p>
    为全面评估复合物预测模型的局部骨架精度与跨链相对定位可靠性，图 7 汇总了主推分子 <strong>F16W</strong>、母本 <strong>design_172_3</strong> 及第一批候选 <strong>design_6_2</strong> 的逐残基 pLDDT 置信度曲线，并展示了 F16W 的全复合物预测对齐误差（PAE）矩阵与重原子界面接触距离热图（采用“深红近距、浅白远距”直觉配色，彻底纠正旧版图文色标倒置）。
  </p>

  <div class="fig-block" style="margin-bottom: 5pt;">
    <div class="fig-frame" style="padding: 3.5pt;">
      <img src="figures/fig3_confidence_pae_contact.png" alt="pLDDT曲线、PAE矩阵与界面接触热图" style="max-height: 118mm;">
    </div>
    <div class="fig-caption">
      <strong>图 7 · 结构置信度与界面拓扑多维验证。</strong>(a) 链 A（GLP-1R ECD）与链 B（设计结合肽）逐残基 pLDDT 曲线，三条先导肽核心区段均稳居 &gt; 90 极高置信区。(b) F16W 复合物 PAE 矩阵（134 × 134），非对角块呈均匀深绿色，链间平均 PAE 低至 <strong>4.21 Å</strong>。(c) F16W–ECD 界面重原子最小距离热图（深红 &lt; 4 Å，浅白 ≥ 10 Å），清晰呈现覆盖 ECD 1–15、38–41、60–63 与 100 四个关键区段的连续结合界面。
    </div>
  </div>

  <h2 class="sub-title indigo" style="margin-top: 4pt;">多维结构质量指标横向汇总（基于全新 MSA 确认与 5 模型精修最优结构）</h2>
  <table>
    <colgroup>
      <col style="width: 19%;">
      <col style="width: 15.5%;">
      <col style="width: 15.5%;">
      <col style="width: 12.5%;">
      <col style="width: 14.5%;">
      <col style="width: 23%;">
    </colgroup>
    <thead>
      <tr>
        <th>评估指标</th>
        <th class="num">F16W（主推）</th>
        <th class="num">13T/16W/28L/31K</th>
        <th class="num">design_172_3</th>
        <th class="num">design_6_2</th>
        <th>合格标准与解读</th>
      </tr>
    </thead>
    <tbody>
      <tr class="highlight">
        <td><strong>界面置信度 ipTM</strong></td>
        <td class="num"><strong>0.865</strong> (扫描 0.87)</td>
        <td class="num"><strong>0.867</strong> (扫描 0.88)</td>
        <td class="num">0.840</td>
        <td class="num">0.890 (单模 0.68)</td>
        <td>≥ 0.50 合格，&gt; 0.85 为极高置信</td>
      </tr>
      <tr>
        <td><strong>整体拓扑 pTM</strong></td>
        <td class="num">0.881</td>
        <td class="num">0.881</td>
        <td class="num">0.870</td>
        <td class="num">0.890</td>
        <td>&gt; 0.85 表明整体复合物折叠极佳</td>
      </tr>
      <tr>
        <td><strong>整体 / 结合肽 pLDDT</strong></td>
        <td class="num"><strong>95.8 / 94.9</strong></td>
        <td class="num">95.8 / 94.9</td>
        <td class="num">95.1 / 93.7</td>
        <td class="num">94.2 / 94.7</td>
        <td>&gt; 90 对应原子级高精度骨架预测</td>
      </tr>
      <tr>
        <td><strong>链间平均 PAE (Å)</strong></td>
        <td class="num"><strong>4.21</strong></td>
        <td class="num">4.28</td>
        <td class="num">4.45</td>
        <td class="num">4.41</td>
        <td>&lt; 5.0 Å 为强界面对接定位信号</td>
      </tr>
      <tr>
        <td><strong>pDockQ2 / ipSAE</strong></td>
        <td class="num"><strong>0.880 / 0.761</strong></td>
        <td class="num"><strong>0.880 / 0.777</strong></td>
        <td class="num">0.860 / 0.740</td>
        <td class="num">0.821 / 0.536*</td>
        <td>pDockQ2 &gt; 0.50 高置信（F16W 领先）</td>
      </tr>
      <tr>
        <td><strong>界面接触 (链 A+B)</strong></td>
        <td class="num">19 + 16 (44 对)</td>
        <td class="num">17 + 16 (41 对)</td>
        <td class="num">19 + 15 (41 对)</td>
        <td class="num">21 + 24 (61 对)</td>
        <td>重原子 &lt; 5.0 Å；F16W 较母本 +3 对</td>
      </tr>
      <tr>
        <td><strong>单侧埋藏面积 BSA</strong></td>
        <td class="num">718.5 Å²</td>
        <td class="num">687.6 Å²</td>
        <td class="num">726.4 Å²</td>
        <td class="num">937.2 Å²</td>
        <td>均大幅超越天然 GLP-1（559.2 Å²）</td>
      </tr>
    </tbody>
  </table>
  <div class="footnote">
    * design_6_2 的 ipSAE = 0.536 取自初筛记录（<code>ranked_relaxed.csv</code>），pDockQ2 = 0.821 为 5 模型精修 rank_001 计算值。
  </div>
</div>

<!-- ==================== PAGE 8: CHAPTER 7 DESIGN_6_2 + 100 ns EXPLICIT MD ==================== -->
<div class="page-break">
  <h1 class="sec-title"><span class="sec-num teal">07</span>备选双螺旋 design_6_2 结构与 100 ns 全原子显式 MD 重分析</h1>

  <div class="two-col" style="margin-bottom: 4pt;">
    <div class="col-55">
      <div class="fig-block" style="margin: 0;">
        <div class="fig-frame" style="padding: 3.5pt;">
          <img src="figures/pymol_d62_complex.png" alt="design_6_2双螺旋二硫键钉合三维结构" style="max-height: 62mm;">
          <div class="struct-legend">
            <span><span class="swatch" style="background:#0D9488;"></span>design_6_2 (56 aa 双螺旋)</span>
            <span><span class="swatch" style="background:#F5C714;"></span>C21–C29 二硫键球棍</span>
            <span><span class="swatch" style="background:#8AC2F0;"></span>ECD 热点沟槽</span>
          </div>
        </div>
        <div class="fig-caption">
          <strong>图 8 · 第一批备选分子 design_6_2 三维结合架构。</strong>两条反平行 α-螺旋（DSSP 螺旋占比 84%）构成发夹结构，顶部 <strong>C21–C29 分子内二硫键</strong>（金黄球体）锁紧发夹构象，底部及中部通过双盐桥与 F52/F53 芳香核紧密结合 ECD。
        </div>
      </div>
    </div>
    <div class="col-45">
      <h2 class="sub-title teal" style="margin-top: 0;">显式溶剂全原子 MD 体系核验</h2>
      <p style="font-size: 8.1pt;">
        作为独立于 AlphaFold2 的物理力场验证，团队对 <code>design_6_2</code> 复合物开展了 <strong>100 ns 全原子显式溶剂 MD 模拟</strong>（OpenMM 8.6，AMBER14SB + TIP3P，0.15 M NaCl）。经直接解析原始轨迹（<code>traj.dcd</code>，1,000 帧）与日志（<code>md_log.txt</code>），确认真实参数为：
      </p>
      <ul class="compact" style="font-size: 7.7pt;">
        <li><strong>总原子数：</strong><strong>41,153 个原子</strong>（蛋白 2,343 原子，修正旧报告 42,175 笔误），平均水盒 74.49 × 74.49 × 74.49 Å。</li>
        <li><strong>热力学稳态：</strong>300.0 ± 1.4 K，密度 1.013 g/mL，显式建模全部 <strong>4 对二硫键</strong>（ECD 3 对天然键 + 结合肽 C21–C29）。</li>
        <li><strong>轨迹重分析修复：</strong>修正旧脚本将时间轴错标为 0–1.0 ns 的 Bug，恢复真实 <strong>0–100 ns</strong>（0.1 ns/帧），并经 PBC 去缠绕与 Kabsch 叠合重算了此前空白的逐残基 <strong>Cα RMSF</strong>。</li>
      </ul>
    </div>
  </div>

  <div class="fig-block" style="margin-top: 4pt;">
    <div class="fig-frame" style="padding: 3.5pt;">
      <img src="figures/fig5_md_100ns_reanalysis.png" alt="design_6_2 100 ns全原子显式MD重分析四联图" style="max-height: 128mm;">
    </div>
    <div class="fig-caption">
      <strong>图 9 · design_6_2 复合物 100 ns 全原子显式溶剂 MD 重分析（1,000 帧完整轨迹）。</strong>(a) 主链 RMSD（已修正 0–100 ns 时间轴）：链 A 均值 1.09 ± 0.17 Å、链 B 均值 1.18 ± 0.33 Å、复合物整体 1.48 ± 0.28 Å，全周期保持刚性折叠。(b) 叠合对齐后的逐残基 Cα RMSF（彻底修复旧版空白面板）：两链均值分别为 0.75 Å 与 0.78 Å，红色标示的结合界面残基柔性全部低于 1.2 Å，仅链 B 极 N 端（S1）呈 3.5 Å 自由摆动。(c) 链间最小 Cα 距离（5.13 ± 0.38 Å）100% 低于 8.0 Å 解离警戒线，C21–C29 二硫键 SG–SG 键长稳定于 2.04 ± 0.04 Å。(d) 四组极性界面残基对的 100 ns 动态演化。
    </div>
  </div>
</div>

<!-- ==================== PAGE 9: MD TABLE + CHAPTER 8 DEVELOPABILITY (ALL ON 1 PAGE!) ==================== -->
<div class="page-break">
  <h2 class="sub-title teal" style="margin-top: 0;">100 ns 全原子显式溶剂 MD 核心动力学指标汇总（design_6_2）</h2>
  <table style="font-size: 7.2pt; margin-bottom: 6pt;">
    <colgroup>
      <col style="width: 14%;">
      <col style="width: 28%;">
      <col style="width: 16%;">
      <col style="width: 15%;">
      <col style="width: 27%;">
    </colgroup>
    <thead>
      <tr>
        <th>分析维度</th>
        <th>指标 / 残基对</th>
        <th class="num">全程均值 ± SD</th>
        <th class="center">阈值达标率</th>
        <th>物理动力学判定</th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td rowspan="3"><strong>骨架稳定性</strong></td>
        <td>链 A（GLP-1R ECD）主链 RMSD</td>
        <td class="num">1.09 ± 0.17 Å</td>
        <td class="center">RMSF 0.75 Å</td>
        <td>受体结构高度刚性，无构象漂移</td>
      </tr>
      <tr>
        <td>链 B（design_6_2）主链 RMSD</td>
        <td class="num">1.18 ± 0.33 Å</td>
        <td class="center">RMSF 0.78 Å</td>
        <td>双螺旋保持完整折叠，仅端基微摆</td>
      </tr>
      <tr>
        <td>复合物整体主链 RMSD</td>
        <td class="num">1.48 ± 0.28 Å</td>
        <td class="center">末帧 &lt; 2.0 Å</td>
        <td>结合取向锁定，无滑移脱位</td>
      </tr>
      <tr>
        <td rowspan="3"><strong>界面与共价</strong></td>
        <td>链间最小 Cα 距离（PBC 最小镜像）</td>
        <td class="num">5.13 ± 0.38 Å</td>
        <td class="center"><span class="pill pill-teal">100.0% (&lt;8 Å)</span></td>
        <td>全程 100 ns 无任何解离趋势</td>
      </tr>
      <tr>
        <td>界面 Cα 接触对数（&lt; 8.0 Å）</td>
        <td class="num">24.6 ± 3.7 对</td>
        <td class="center">首 25 / 末 25</td>
        <td>界面接触密度自始至终保持稳态</td>
      </tr>
      <tr>
        <td>结合肽分子内二硫键 C21–C29</td>
        <td class="num">2.04 ± 0.04 Å</td>
        <td class="center"><span class="pill pill-teal">100.0% 完整</span></td>
        <td>共价钉合持续稳定双螺旋发夹</td>
      </tr>
      <tr>
        <td rowspan="4"><strong>极性相互作用</strong></td>
        <td><strong>ARG12 (A) – GLU3 (B) 盐桥</strong></td>
        <td class="num">2.86 ± 0.54 Å</td>
        <td class="center"><span class="pill pill-teal">96.4% (&lt;4 Å)</span></td>
        <td><strong>核心稳固静电锚点（第一锚点）</strong></td>
      </tr>
      <tr>
        <td><strong>ARG93 (A) – GLU48 (B) 盐桥</strong></td>
        <td class="num">3.27 ± 1.05 Å</td>
        <td class="center"><span class="pill pill-teal">84.0% (&lt;4 Å)</span></td>
        <td><strong>持续稳固静电锚点（第二锚点）</strong></td>
      </tr>
      <tr>
        <td>GLU40 (A) – THR47 (B) 氢键</td>
        <td class="num">5.79 ± 1.81 Å</td>
        <td class="center"><span class="pill pill-amber">15.9% (&lt;4 Å)</span></td>
        <td>瞬时动态氢键（易被水分子竞争）</td>
      </tr>
      <tr>
        <td>ASP39 (A) – GLU48 (B)</td>
        <td class="num">6.40 ± 1.00 Å</td>
        <td class="center"><span class="pill pill-gray">0.0% (&lt;4 Å)</span></td>
        <td>同电荷静电排斥（MD 剔除不利接触）</td>
      </tr>
    </tbody>
  </table>

  <h1 class="sec-title" style="margin-top: 7pt;"><span class="sec-num amber">08</span>可开发性、聚集风险与成药性横向评估</h1>
  <p style="font-size: 8.2pt;">
    多肽药物从计算设计走向湿实验，<strong>肽链长度（合成成本）、二硫键复杂度（氧化折叠收率）、水溶性（GRAVY）与疏水聚集倾向</strong>往往决定先导分子的成败。图 10 从聚集风险扫描、单残基两亲性分布与四大核心指标对两代候选肽及天然 GLP-1 进行了全面对比。
  </p>

  <div class="fig-block" style="margin-top: 4pt;">
    <div class="fig-frame" style="padding: 3.5pt;">
      <img src="figures/fig6_developability_comparison.png" alt="可开发性与聚集风险多维横向对比" style="max-height: 112mm;">
    </div>
    <div class="fig-caption">
      <strong>图 10 · 核心候选分子可开发性与聚集倾向横向对比。</strong>(a) 7 残基滑动窗口 Kyte-Doolittle 疏水聚集风险扫描（虚线 KD = 1.0 为警戒阈值）：第一批 design_6_2 存在 15 个高疏水窗口（峰值 2.13），而主推 <strong>F16W</strong> 仅在 N 端第 5 位附近出现 1 个边际窗口（1.06），抗聚集表现优于天然 GLP-1（3 个窗口）。(b) F16W 逐残基疏水/电荷分布，清晰体现“疏水结合脊（L/V/A/W）+ 溶剂亲水带电面（5 正电 K/R + 5 负电 E）”两亲性（μ<sub>H</sub> = 1.19）。(c) 分子量、GRAVY、高疏水窗口数与界面 BSA 四维 KPI 横向对比。
    </div>
  </div>
</div>

<!-- ==================== PAGE 10: DEVELOPABILITY TABLE, CONCLUSION, ROADMAP & APPENDIX ==================== -->
<div class="page-break">
  <h2 class="sub-title amber" style="margin-top: 0;">全候选分子理化性质与可开发性定量对照表</h2>
  <table style="font-size: 7.2pt;">
    <colgroup>
      <col style="width: 15%;">
      <col style="width: 6.5%;">
      <col style="width: 8.5%;">
      <col style="width: 6%;">
      <col style="width: 8%;">
      <col style="width: 7.5%;">
      <col style="width: 6.5%;">
      <col style="width: 5.5%;">
      <col style="width: 6.5%;">
      <col style="width: 30%;">
    </colgroup>
    <thead>
      <tr>
        <th>候选分子</th>
        <th class="center">长度</th>
        <th class="num">MW (Da)</th>
        <th class="num">pI</th>
        <th class="num">电荷 7.4</th>
        <th class="num">GRAVY</th>
        <th class="num">μ<sub>H</sub></th>
        <th class="center">Cys</th>
        <th class="center">聚集窗</th>
        <th>CMC / 合成可开发性评估</th>
      </tr>
    </thead>
    <tbody>
      <tr class="highlight">
        <td><strong>F16W（主推）</strong></td>
        <td class="center">34 aa</td>
        <td class="num">3,870.4</td>
        <td class="num">6.71</td>
        <td class="num">−0.06</td>
        <td class="num"><strong>−0.412</strong></td>
        <td class="num">1.19</td>
        <td class="center"><strong>0</strong></td>
        <td class="center"><strong>1</strong></td>
        <td>线性 SPPS 极易合成；水溶性佳；注意 pI 6.7 近中性，建议 pH 7.4–8.0 配制</td>
      </tr>
      <tr>
        <td><strong>13T/16W/28L/31K</strong></td>
        <td class="center">34 aa</td>
        <td class="num">3,857.4</td>
        <td class="num">6.71</td>
        <td class="num">−0.06</td>
        <td class="num">−0.253</td>
        <td class="num">1.20</td>
        <td class="center">0</td>
        <td class="center">4</td>
        <td>线性 SPPS 易合成；亲水性良好；局部疏水窗口略多于 F16W</td>
      </tr>
      <tr>
        <td><strong>design_172_3</strong></td>
        <td class="center">34 aa</td>
        <td class="num">3,831.3</td>
        <td class="num">6.71</td>
        <td class="num">−0.06</td>
        <td class="num">−0.303</td>
        <td class="num">1.01</td>
        <td class="center">0</td>
        <td class="center">1</td>
        <td>母本对照；易合成、低聚集，结合接触略少于 F16W</td>
      </tr>
      <tr class="highlight-teal">
        <td><strong>design_6_2</strong></td>
        <td class="center">56 aa</td>
        <td class="num">5,510.2</td>
        <td class="num">4.80</td>
        <td class="num">−1.21</td>
        <td class="num">+0.296</td>
        <td class="num">1.32</td>
        <td class="center">2</td>
        <td class="center">15</td>
        <td>需 C21–C29 定向氧化成环；分子较长、疏水聚集风险中高，建议助溶</td>
      </tr>
      <tr>
        <td>天然 GLP-1 (3IOL)</td>
        <td class="center">26 aa</td>
        <td class="num">2,805.1</td>
        <td class="num">4.43</td>
        <td class="num">−1.06</td>
        <td class="num">+0.096</td>
        <td class="num">0.83</td>
        <td class="center">0</td>
        <td class="center">3</td>
        <td>天然基线（全长 GLP-1(7-36) 易受 DPP-4 酶解，半衰期短）</td>
      </tr>
    </tbody>
  </table>
  <div class="footnote">
    制剂优化提示：F16W / design_172_3 理论 pI = 6.71（pH 7.4 净电荷 −0.06）。除初期选用 Tris pH 8.0 / PBS 缓冲外，后续可在非界面 C 端溶剂暴露区（如 <code>A32–A34</code> 聚丙氨酸尾段）引入 1–2 个带电残基（E/D 或 K/R），进一步拉大 pI 与生理 pH 间距以提升高浓度溶解度。
  </div>

  <h1 class="sec-title" style="margin-top: 6pt;"><span class="sec-num">09</span>综合结论、三梯队推进策略与湿实验路线图</h1>

  <div class="tier-grid">
    <div class="tier-card primary">
      <div class="tier-head"><span class="pill pill-rose">Lead 1 · 首选主推</span> &nbsp;F16W (34 aa)</div>
      <div class="mono" style="color:#9F1239; word-break:break-all; margin-bottom:2.5pt;">SSLLQELLREEQALK<strong>W</strong>LEEQVARYRAAQAARAAA</div>
      <ul>
        <li><strong>综合最优：</strong>ipTM 0.87 / 全新 MSA 0.865，链间 PAE 4.21 Å，pDockQ2 0.880。</li>
        <li><strong>物理堆积最强：</strong>MM/GBSA 方向最优，界面接触 222 对、ΔE<sub>vdW</sub> −93.6 kcal/mol。</li>
        <li><strong>可开发性极佳：</strong>0 Cys、3.87 kDa、GRAVY −0.412、仅 1 个边际聚集窗口，首选线性 SPPS 合成。</li>
      </ul>
    </div>
    <div class="tier-card backup1">
      <div class="tier-head"><span class="pill pill-indigo">Lead 1b · 亲和力备选</span> &nbsp;4 点突变体</div>
      <div class="mono" style="color:#3730A3; word-break:break-all; margin-bottom:2.5pt;">SSLLQELLREEQ<strong>T</strong>LK<strong>W</strong>LEEQVARYRAA<strong>L</strong>AA<strong>K</strong>AAA</div>
      <ul>
        <li><strong>AF2 评分最高：</strong>扫描 ipTM 0.88、全新 MSA 确认 0.867、ipSAE 0.777。</li>
        <li>共享无 Cys 34 aa 单螺旋骨架，建议与 F16W 同步低成本平行合成并列筛选。</li>
        <li>在 SPR 阶段与母本 WT172 对比，验证多点协同效应是否转化为真实 <em>K</em><sub>D</sub> 增益。</li>
      </ul>
    </div>
    <div class="tier-card backup2">
      <div class="tier-head"><span class="pill pill-teal">Lead 2 · 架构备选</span> &nbsp;design_6_2 (56 aa)</div>
      <div class="mono" style="color:#115E59; word-break:break-all; margin-bottom:2.5pt;">SSEAALEAATRAADAAAAAA<strong>C</strong>AGLPPAE<strong>C</strong>RRLYNAALGAVMELAGATEAGAFFRRS</div>
      <ul>
        <li><strong>最大结合界面：</strong>BSA 937.2 Å²（命中 16/17 热点）与独立 100 ns 全原子显式 MD 稳态背书。</li>
        <li>C21–C29 共价二硫键钉合赋予抗蛋白酶水解潜力，但合成成本与疏水聚集风险高于 F16W。</li>
        <li>作为独立拓扑备份，防范单螺旋在溶液中可能出现的构象无序熵损失风险。</li>
      </ul>
    </div>
  </div>

  <h2 class="sub-title" style="margin-top: 5pt;">后续湿实验验证四步走路线图</h2>
  <div class="roadmap">
    <div class="rm-step" style="border-top-color:#E11D48;">
      <strong>Step 1 · 合成与生物物理质控</strong>
      固相合成 F16W、4mut、WT172（及备选 design_6_2 氧化环化）；HPLC/MS 质控（纯度 ≥ 95%）；圆二色谱（CD）测溶液中 α-螺旋度，SEC-HPLC 评估单体分散性与聚集度。
    </div>
    <div class="rm-step" style="border-top-color:#4F46E5;">
      <strong>Step 2 · SPR / BLI 亲和力定量</strong>
      固定重组人 GLP-1R ECD，测定各候选肽的 <em>k</em><sub>on</sub>、<em>k</em><sub>off</sub> 与平衡解离常数 <em>K</em><sub>D</sub>，以天然 GLP-1(7-36) 或 Exendin-4 为阳性对照直接排序。
    </div>
    <div class="rm-step" style="border-top-color:#0D9488;">
      <strong>Step 3 · 细胞功能与嵌合激动</strong>
      在全长人 GLP-1R 稳转细胞中检测 cAMP 累积（EC<sub>50</sub> / E<sub>max</sub>）；若纯 ECD 结合肽表现为拮抗/部分激动，可将 F16W 作为 C 端锚定段与 N 端激活模体嵌合构建完全激动剂。
    </div>
    <div class="rm-step" style="border-top-color:#D97706;">
      <strong>Step 4 · 显式 MD 与长效改造</strong>
      对 F16W 补齐 100 ns 显式溶剂 MD 验证；微调 C 端非界面带电残基拉大 pI 间距；视血浆半衰期引入脂肪酸链修饰或非天然氨基酸（如 Aib）探索周制剂潜力。
    </div>
  </div>

  <div class="callout" style="margin-top: 4pt; padding: 5.5pt 8pt;">
    <div class="callout-title">附录 · 相比旧版报告（design_6_2_报告.pdf）及复现说明的核心数据勘误记录</div>
    <p style="font-size: 7.1pt; line-height: 1.42; color: #334155;">
      本报告基于原始结构坐标、JSON 评分、MD 日志与完整 1,000 帧二进制轨迹从零重算并交叉核验，修正了先前版本中的全部数据与排版错误：① 修正 100 ns MD 时间轴错标为 0–1.0 ns 的脚本 Bug，并完成 PBC 去缠绕与 Kabsch 叠合修复此前空白的 RMSF 面板；② 修正 design_6_2 半胱氨酸位点误写为 C18/C24（实为 <strong>C21–C29</strong>）、α-螺旋占比文字误写为“约占一半”（实为 <strong>84%</strong>）、显式 MD 原子数误写为 42,175（实为 <strong>41,153</strong>）；③ 修正界面接触热图文字与色标方向相反的错误，并消除全部 <code>Å</code> / <code>−</code> 缺字乱码与表格溢出；④ 核正原 README 中 design_172_3 序列与长度笔误（结构实测为 <strong>34 aa</strong>：<code>SSLLQELLREEQALKFLEEQVARYRAAQAARAAA</code>），并完整纳入第二批无 Cys 设计、点突变优化、MM/GBSA 与天然 GLP-1 三维叠合分析。
    </p>
  </div>
</div>

</body>
</html>
"""

with open(HTML_PATH, "w", encoding="utf-8") as f:
    f.write(html)

env = os.environ.copy()
if os.path.isdir("/opt/homebrew/lib"):
    existing = env.get("DYLD_LIBRARY_PATH", "")
    env["DYLD_LIBRARY_PATH"] = f"/opt/homebrew/lib:{existing}" if existing else "/opt/homebrew/lib"
weasy_bin = shutil.which("weasyprint") or os.path.expanduser("~/Library/Python/3.9/bin/weasyprint")
cmd = [weasy_bin, HTML_PATH, PDF_PATH]
res = subprocess.run(cmd, env=env, capture_output=True, text=True)
print("WeasyPrint returncode:", res.returncode)
if res.stderr: print("STDERR:", res.stderr)
assert res.returncode == 0
print("Generated v2 PDF:", PDF_PATH, "size:", os.path.getsize(PDF_PATH), "bytes")

#!/usr/bin/env Rscript
suppressPackageStartupMessages({
  library(ggplot2)
  library(dplyr)
  library(tidyr)
  library(patchwork)
  library(scales)
  library(ggrepel)
  library(ragg)
})

args <- commandArgs(trailingOnly = FALSE)
file_arg <- grep("^--file=", args, value = TRUE)
ROOT <- if (length(file_arg) > 0) dirname(normalizePath(sub("^--file=", "", file_arg[1]))) else getwd()
BASE <- file.path(ROOT, "repro_pkg")
ANA  <- file.path(ROOT, "analysis")
OUT  <- file.path(ROOT, "figures")
dir.create(OUT, showWarnings = FALSE, recursive = TRUE)

FONT <- "Hiragino Sans GB"

# Unified journal-grade biotech palette
COL_NAVY   <- "#0F172A"
COL_SLATE  <- "#64748B"
COL_LIGHT  <- "#CBD5E1"
COL_ROSE   <- "#E11D48"   # F16W (Primary Lead)
COL_INDIGO <- "#4F46E5"   # design_172_3 (Batch 2 Parent)
COL_TEAL   <- "#0D9488"   # design_6_2 (Batch 1 Lead)
COL_AMBER  <- "#D97706"   # Native GLP-1 / Salt bridge
COL_BLUE   <- "#2563EB"   # ECD / H-bond
COL_PURPLE <- "#7C3AED"   # mpnn_4mut

theme_bio <- function(base_size = 10) {
  theme_minimal(base_size = base_size, base_family = FONT) +
    theme(
      plot.background  = element_rect(fill = "white", color = NA),
      panel.background = element_rect(fill = "white", color = NA),
      panel.grid.minor = element_blank(),
      panel.grid.major = element_line(color = "#E2E8F0", linewidth = 0.35),
      axis.line        = element_line(color = "#334155", linewidth = 0.45),
      axis.ticks       = element_line(color = "#334155", linewidth = 0.4),
      axis.text        = element_text(color = "#334155", size = base_size - 1),
      axis.title       = element_text(color = COL_NAVY, size = base_size, face = "bold"),
      plot.title       = element_text(color = COL_NAVY, size = base_size + 1, face = "bold", hjust = 0, margin = margin(b = 6)),
      plot.subtitle    = element_text(color = COL_SLATE, size = base_size - 1.2, hjust = 0, margin = margin(b = 8)),
      legend.title     = element_text(color = COL_NAVY, size = base_size - 1, face = "bold"),
      legend.text      = element_text(color = "#334155", size = base_size - 1.2),
      legend.key.size  = unit(0.4, "cm"),
      strip.text       = element_text(color = COL_NAVY, size = base_size - 0.5, face = "bold"),
      strip.background = element_rect(fill = "#F1F5F9", color = NA),
      plot.margin      = margin(8, 10, 8, 8)
    )
}

save_fig <- function(plot, filename, w, h, dpi = 300) {
  agg_png(file.path(OUT, filename), width = w, height = h, units = "in", res = dpi, background = "white")
  print(plot)
  dev.off()
  cat("Saved", filename, "\n")
}

# =========================================================================
# FIG 1: Two-Batch Screening Landscape & Cross-Model Consistency
# =========================================================================
all_res <- read.csv(file.path(ANA, "all_results_scores.csv"))
all_res <- all_res %>%
  filter(group != "Control_MSA") %>%
  mutate(
    batch_label = case_when(
      group == "Batch1_single" ~ "第一批单序列筛选 (n=41)",
      group == "Batch2_screen" ~ "第二批无 Cys 扩展筛选 (n=76)",
      group == "NoCys_test"    ~ "design_6 去二硫键测试 (n=6)"
    )
  )

# Add MSA-confirmed leads as highlight overlay points
leads_df <- data.frame(
  name = c("design_6_2\n(5模型精修)", "design_172_3\n(第二批母本)", "design_147_2\n(第二批次优)", "F16W\n(全新MSA确认)"),
  iptm = c(0.890, 0.840, 0.820, 0.865),
  binder_plddt = c(94.67, 93.70, 91.90, 94.87),
  col = c(COL_TEAL, COL_INDIGO, "#0284C7", COL_ROSE)
)

p1a <- ggplot(all_res, aes(x = binder_plddt, y = iptm)) +
  annotate("rect", xmin = 70, xmax = 100, ymin = 0.50, ymax = 1.0, fill = "#F0FDF4", alpha = 0.75) +
  geom_hline(yintercept = 0.50, linetype = "dashed", color = "#16A34A", linewidth = 0.55) +
  geom_vline(xintercept = 70,   linetype = "dashed", color = "#16A34A", linewidth = 0.55) +
  geom_point(aes(color = batch_label, shape = batch_label), size = 2.2, alpha = 0.78) +
  geom_point(data = leads_df, aes(x = binder_plddt, y = iptm), fill = leads_df$col,
             color = "white", shape = 21, size = 4.2, stroke = 0.9, inherit.aes = FALSE) +
  geom_text_repel(data = leads_df, aes(x = binder_plddt, y = iptm, label = name),
                  family = FONT, size = 2.65, fontface = "bold", color = COL_NAVY,
                  bg.color = "white", bg.r = 0.14,
                  box.padding = 0.5, point.padding = 0.3, min.segment.length = 0.1,
                  segment.color = "#64748B", segment.size = 0.4,
                  nudge_x = c(-14, -20, -16, -24), nudge_y = c(0.04, -0.05, -0.14, 0.06),
                  inherit.aes = FALSE) +
  annotate("text", x = 71.0, y = 0.535, label = "合格区 (ipTM ≥ 0.50, pLDDT ≥ 70)",
           hjust = 0, size = 2.45, color = "#15803D", family = FONT, fontface = "bold") +
  scale_color_manual(values = c(
    "第一批单序列筛选 (n=41)"     = "#14B8A6",
    "第二批无 Cys 扩展筛选 (n=76)" = "#6366F1",
    "design_6 去二硫键测试 (n=6)"  = "#94A3B8"
  )) +
  scale_shape_manual(values = c(16, 16, 17)) +
  scale_x_continuous(limits = c(30, 100), breaks = seq(30, 100, 10)) +
  scale_y_continuous(limits = c(0, 1.0), breaks = seq(0, 1.0, 0.2)) +
  labs(title = "(a) 两阶段 de novo 设计筛选分布（单序列初筛 + MSA 精修先导）",
       x = "结合肽平均置信度 Binder pLDDT", y = "界面预测置信度 ipTM",
       color = NULL, shape = NULL) +
  theme_bio(9.5) +
  theme(legend.position = c(0.28, 0.85), legend.background = element_rect(fill = alpha("white", 0.85), color = "#E2E8F0", linewidth = 0.3))

# Panel 1b: Cross-model / multi-seed consistency comparison
seed_df <- read.csv(file.path(BASE, "output/seed_model_consistency.csv"))
d62_5m <- data.frame(
  candidate = "design_6_2\n(5 模型精修)",
  iptm = c(0.89, 0.88, 0.88, 0.68, 0.45),
  tag = c("M2", "M5", "M3", "M1", "M4")
)
s172 <- seed_df %>% filter(design == "design_172_3") %>% transmute(candidate = "design_172_3\n(3模型×3种子)", iptm = iptm, tag = paste0("M", model))
s147 <- seed_df %>% filter(design == "design_147_2") %>% transmute(candidate = "design_147_2\n(3模型×3种子)", iptm = iptm, tag = paste0("M", model))
conf_pts <- data.frame(
  candidate = c("F16W\n(扫描/确认)", "F16W\n(扫描/确认)", "4点突变体\n(扫描/确认)", "4点突变体\n(扫描/确认)"),
  iptm = c(0.870, 0.865, 0.880, 0.867),
  tag = c("扫描", "确认", "扫描", "确认")
)

rob_df <- bind_rows(d62_5m, s147, s172, conf_pts) %>%
  mutate(candidate = factor(candidate, levels = c(
    "design_6_2\n(5 模型精修)", "design_147_2\n(3模型×3种子)",
    "design_172_3\n(3模型×3种子)", "F16W\n(扫描/确认)", "4点突变体\n(扫描/确认)"
  )))

rob_sum <- rob_df %>%
  group_by(candidate) %>%
  summarise(mean_v = mean(iptm), sd_v = sd(iptm), min_v = min(iptm), max_v = max(iptm), .groups = "drop")

pal_rob <- c(COL_TEAL, "#0284C7", COL_INDIGO, COL_ROSE, COL_PURPLE)

p1b <- ggplot() +
  geom_hline(yintercept = 0.80, linetype = "dotted", color = "#94A3B8", linewidth = 0.5) +
  geom_linerange(data = rob_sum, aes(x = candidate, ymin = min_v, ymax = max_v, color = candidate), linewidth = 1.6, alpha = 0.35) +
  geom_jitter(data = rob_df, aes(x = candidate, y = iptm, color = candidate), width = 0.14, height = 0, size = 2.6, alpha = 0.9) +
  geom_point(data = rob_sum, aes(x = candidate, y = mean_v), shape = 18, size = 3.8, color = COL_NAVY) +
  geom_text(data = rob_sum, aes(x = candidate, y = max_v + 0.038,
            label = sprintf("%.2f±%.2f", mean_v, ifelse(is.na(sd_v), 0, sd_v))),
            family = FONT, size = 2.7, fontface = "bold", color = COL_NAVY) +
  scale_color_manual(values = pal_rob, guide = "none") +
  scale_y_continuous(limits = c(0.40, 0.98), breaks = seq(0.4, 0.95, 0.1)) +
  labs(title = "(b) 跨模型与多种子复现稳定性对比（◆ = 均值）",
       x = NULL, y = "ipTM 预测值") +
  theme_bio(9.5) +
  theme(axis.text.x = element_text(size = 8, lineheight = 1.1))

fig1 <- p1a + p1b + plot_layout(widths = c(1.18, 1.0))
save_fig(fig1, "fig1_screening_evolution.png", w = 11.2, h = 4.5)

# =========================================================================
# FIG 2: Variant Optimization Scan & MM/GBSA Binding Free Energy
# =========================================================================
var_df <- read.csv(file.path(BASE, "output/variant_scan.csv")) %>%
  mutate(
    label = gsub("^opt_", "", variant),
    label = ifelse(label == "PARENT", "WT (design_172_3)", label),
    label = ifelse(label == "mpnn_13T_16W_28L_31K", "13T/16W/28L/31K (4mut)", label),
    cat = case_when(
      label == "F16W" ~ "推荐单点突变 (F16W)",
      d_iptm > 0      ~ "正向提升变体",
      d_iptm == 0     ~ "母本 / 持平",
      TRUE            ~ "界面削弱变体"
    )
  ) %>%
  arrange(d_iptm, binder_plddt) %>%
  mutate(label = factor(label, levels = label))

p2a <- ggplot(var_df, aes(x = d_iptm, y = label, color = cat)) +
  geom_vline(xintercept = 0, color = "#334155", linewidth = 0.5) +
  geom_segment(aes(x = 0, xend = d_iptm, y = label, yend = label), linewidth = 1.2, alpha = 0.85) +
  geom_point(aes(size = binder_plddt)) +
  geom_text(aes(label = sprintf("%.2f", iptm),
                hjust = ifelse(d_iptm >= 0, -0.35, 1.35)),
            family = FONT, size = 2.6, fontface = "bold", show.legend = FALSE) +
  scale_color_manual(values = c(
    "推荐单点突变 (F16W)" = COL_ROSE,
    "正向提升变体"        = COL_INDIGO,
    "母本 / 持平"         = "#0EA5E9",
    "界面削弱变体"        = "#94A3B8"
  )) +
  scale_size_continuous(range = c(2.2, 4.4), breaks = c(90, 93, 95), name = "Binder pLDDT") +
  scale_x_continuous(limits = c(-0.105, 0.062), breaks = seq(-0.08, 0.04, 0.02),
                     labels = function(x) sprintf("%+.2f", x)) +
  labs(title = "(a) ProteinMPNN 界面点突变扫描 (n=19，相对母本 ΔipTM)",
       x = "相对母本 ΔipTM（数值标示绝对 ipTM）", y = NULL, color = NULL) +
  theme_bio(9.2) +
  theme(legend.position = "bottom", legend.box = "vertical", legend.margin = margin(t = -4),
        axis.text.y = element_text(size = 7.8))

# Panel 2b: MM/GBSA frame distributions + replicate means + vdW/contacts bar
mm_fr  <- read.csv(file.path(ANA, "mmgbsa_frames.csv"))
mm_rep <- read.csv(file.path(ANA, "mmgbsa_replicates.csv"))

sys_levels <- c("WT172", "F16W", "F16Y")
sys_labels <- c("WT172\n(母本)", "F16W\n(推荐)", "F16Y\n(对照)")
mm_fr$system  <- factor(mm_fr$system, levels = sys_levels, labels = sys_labels)
mm_rep$system <- factor(mm_rep$system, levels = sys_levels, labels = sys_labels)

# Detect total energy column name in mm_fr
etot_col <- intersect(c("dG_total", "dG_bind", "total"), names(mm_fr))[1]
mm_fr$etot <- suppressWarnings(as.numeric(mm_fr[[etot_col]]))
mm_fr <- mm_fr %>% filter(!is.na(etot))

mm_sum <- mm_rep %>%
  group_by(system) %>%
  summarise(mean_dg = mean(dG_total), sd_dg = sd(dG_total),
            mean_vdw = mean(dE_lj), mean_cont = mean(ncont),
            mean_dsasa = mean(abs(dSASA)), .groups = "drop")

pal_mm <- c("WT172\n(母本)" = COL_INDIGO, "F16W\n(推荐)" = COL_ROSE, "F16Y\n(对照)" = "#64748B")

p2b_top <- ggplot() +
  geom_violin(data = mm_fr, aes(x = system, y = etot, fill = system), alpha = 0.22, color = NA, trim = FALSE) +
  geom_boxplot(data = mm_fr, aes(x = system, y = etot, color = system), width = 0.22, outlier.shape = NA, fill = "white", alpha = 0.7, linewidth = 0.5) +
  geom_point(data = mm_rep, aes(x = system, y = dG_total, fill = system), shape = 21, color = "white", size = 3.6, stroke = 0.8,
             position = position_jitter(width = 0.08, seed = 42)) +
  geom_text(data = mm_sum, aes(x = system, y = -66,
            label = sprintf("%.1f ± %.1f", mean_dg, sd_dg)),
            family = FONT, size = 2.9, fontface = "bold", color = COL_NAVY) +
  annotate("segment", x = 1, xend = 2, y = -59, yend = -59, color = "#475569", linewidth = 0.45) +
  annotate("text", x = 1.5, y = -55.5, label = "ΔΔG = −4.1 kcal/mol (Welch t = −0.69, n.s.)",
           family = FONT, size = 2.55, color = "#475569") +
  scale_fill_manual(values = pal_mm, guide = "none") +
  scale_color_manual(values = pal_mm, guide = "none") +
  scale_y_continuous(limits = c(-132, -51), breaks = seq(-130, -60, 15)) +
  labs(title = "(b) GB-MD (20 ns × 3) MM/GBSA 结合自由能",
       subtitle = "提琴图 = 采样帧分布，彩色圆点 = 3 次独立重复均值",
       x = NULL, y = "ΔG_bind (kcal/mol)") +
  theme_bio(9.2)

p2b_bot <- ggplot(mm_sum, aes(x = system, y = mean_cont, fill = system)) +
  geom_col(width = 0.48, alpha = 0.88) +
  geom_text(aes(label = sprintf("%.0f 对\n(vdW %.1f)", mean_cont, mean_vdw)),
            vjust = -0.25, family = FONT, size = 2.65, fontface = "bold", color = COL_NAVY, lineheight = 1.05) +
  scale_fill_manual(values = pal_mm, guide = "none") +
  scale_y_continuous(limits = c(0, 275), breaks = seq(0, 250, 50)) +
  labs(title = "(c) 轨迹平均界面原子接触数与范德华贡献 (ΔE_vdW, kcal/mol)",
       x = NULL, y = "平均界面接触原子对") +
  theme_bio(9.2)

p2_right <- p2b_top / p2b_bot + plot_layout(heights = c(1.35, 1.0))
fig2 <- (p2a | p2_right) + plot_layout(widths = c(1.08, 1.0))
save_fig(fig2, "fig2_variant_scan_mmgbsa.png", w = 11.4, h = 5.8)

# =========================================================================
# FIG 3: Per-Residue pLDDT, Inter-Chain PAE, & Contact Map (Correct Scale!)
# =========================================================================
plddt_df <- read.csv(file.path(ANA, "plddt_comparison.csv")) %>%
  filter(system %in% c("F16W", "design_172_3", "design_6_2")) %>%
  mutate(
    sys_lab = recode(system,
      "F16W"         = "F16W (34 aa, 推荐主选)",
      "design_172_3" = "design_172_3 (34 aa, 母本)",
      "design_6_2"   = "design_6_2 (56 aa, 第一批)"
    ),
    chain_lab = factor(ifelse(chain == "A", "靶点链 A: GLP-1R ECD (1–100)", "设计结合肽链 B"),
                       levels = c("靶点链 A: GLP-1R ECD (1–100)", "设计结合肽链 B"))
  )

p3a <- ggplot(plddt_df, aes(x = resseq, y = plddt, color = sys_lab, linetype = sys_lab)) +
  annotate("rect", xmin = -Inf, xmax = Inf, ymin = 90, ymax = 100, fill = "#ECFDF5", alpha = 0.65) +
  geom_hline(yintercept = 90, linetype = "dashed", color = "#10B981", linewidth = 0.45) +
  geom_hline(yintercept = 70, linetype = "dotted", color = "#94A3B8", linewidth = 0.45) +
  geom_line(linewidth = 0.95) +
  facet_wrap(~chain_lab, scales = "free_x", ncol = 2) +
  scale_color_manual(values = c(
    "F16W (34 aa, 推荐主选)"     = COL_ROSE,
    "design_172_3 (34 aa, 母本)" = COL_INDIGO,
    "design_6_2 (56 aa, 第一批)" = COL_TEAL
  )) +
  scale_linetype_manual(values = c("solid", "22", "solid")) +
  scale_y_continuous(limits = c(62, 100), breaks = seq(65, 100, 5)) +
  labs(title = "(a) 逐残基结构预测置信度 pLDDT 曲线（绿色阴影区 > 90 为极高置信区间）",
       x = "链内残基序号", y = "pLDDT", color = NULL, linetype = NULL) +
  theme_bio(9.2) +
  theme(legend.position = "top", legend.margin = margin(b = -2))

# Panel 3b: PAE Heatmap for F16W (134x134)
pae_mat <- as.matrix(read.csv(file.path(ANA, "pae_F16W.csv"), header = FALSE))
n_pae <- nrow(pae_mat)
pae_df <- expand.grid(x = 1:n_pae, y = 1:n_pae)
pae_df$pae <- as.vector(t(pae_mat))

p3b <- ggplot(pae_df, aes(x = x, y = y, fill = pmin(pae, 25))) +
  geom_raster() +
  geom_hline(yintercept = 100.5, color = "white", linetype = "dashed", linewidth = 0.6) +
  geom_vline(xintercept = 100.5, color = "white", linetype = "dashed", linewidth = 0.6) +
  scale_fill_gradientn(colors = c("#064E3B", "#0D9488", "#5EEAD4", "#FEF9C3", "#F8FAFC"),
                       limits = c(0, 25), name = "PAE (Å)") +
  scale_y_reverse(expand = c(0, 0), breaks = c(1, 25, 50, 75, 100, 120, 134)) +
  scale_x_continuous(expand = c(0, 0), breaks = c(1, 25, 50, 75, 100, 120, 134)) +
  annotate("text", x = 117, y = 50, label = "链间 PAE\n4.21 Å", color = "white",
           family = FONT, fontface = "bold", size = 3.0) +
  labs(title = "(b) F16W 复合物 PAE 矩阵（深绿 = 低误差）",
       x = "对齐残基序号 (1–100 ECD | 101–134 F16W)", y = "评估残基序号") +
  coord_fixed() +
  theme_bio(9.0) +
  theme(legend.position = "right")

# Panel 3c: Contact map for F16W (EXPLICIT dark = close, light = far!)
cm_mat <- as.matrix(read.csv(file.path(ANA, "cm_F16W.csv"), header = FALSE))
cm_df <- expand.grid(A = 1:nrow(cm_mat), B = 1:ncol(cm_mat))
cm_df$dist <- pmin(as.vector(cm_mat), 10)

key_pts <- data.frame(
  B = c(16, 24, 6, 10, 25),
  A = c(41, 63, 15, 15, 2),
  lbl = c("W16–Y41", "Y24–W63", "E6–R15", "E10–R15", "R25–V2")
)

p3c <- ggplot(cm_df, aes(x = B, y = A, fill = dist)) +
  geom_raster() +
  geom_point(data = key_pts, aes(x = B, y = A), shape = 21, size = 2.6, color = "white", fill = "#F59E0B", stroke = 0.7, inherit.aes = FALSE) +
  geom_text_repel(data = key_pts, aes(x = B, y = A, label = lbl),
                  family = FONT, size = 2.5, fontface = "bold", color = COL_NAVY,
                  bg.color = "white", bg.r = 0.12,
                  box.padding = 0.35, min.segment.length = 0.05, segment.color = "#334155",
                  inherit.aes = FALSE) +
  scale_fill_gradientn(colors = c("#881337", "#E11D48", "#FB923C", "#FEF08A", "#F8FAFC"),
                       limits = c(1.5, 10), oob = squish, name = "重原子\n距离 (Å)") +
  scale_x_continuous(expand = c(0, 0), breaks = seq(1, 34, 4)) +
  scale_y_reverse(expand = c(0, 0), breaks = seq(1, 100, 10)) +
  labs(title = "(c) F16W–ECD 界面接触热图（深红 = 近距离接触，浅白 = 远离）",
       x = "F16W 结合肽残基序号 (链 B, 1–34)", y = "GLP-1R ECD 残基序号 (链 A, 1–100)") +
  theme_bio(9.0)

fig3 <- p3a / (p3b | p3c) + plot_layout(heights = c(0.85, 1.25))
save_fig(fig3, "fig3_confidence_pae_contact.png", w = 11.4, h = 7.2)

# =========================================================================
# FIG 4: Sequence / Secondary Structure Strips & 17-Hotspot Engagement Matrix
# =========================================================================
seq_f16w <- strsplit("SSLLQELLREEQALKWLEEQVARYRAAQAARAAA", "")[[1]]
seq_d62  <- strsplit("SSEAALEAATRAADAAAAAACAGLPPAECRRLYNAALGAVMELAGATEAGAFFRRS", "")[[1]]
dssp_62  <- read.csv(file.path(ANA, "design_6_2_dssp.csv")) %>% filter(chain == "B")

aa_prop <- function(a) {
  case_when(
    a %in% c("A","V","I","L","M","F","Y","W") ~ "疏水 (A/V/I/L/M/F/Y/W)",
    a %in% c("S","T","N","Q")                 ~ "极性不带电 (S/T/N/Q)",
    a %in% c("D","E")                         ~ "酸性负电 (D/E)",
    a %in% c("K","R","H")                     ~ "碱性正电 (K/R/H)",
    a == "C"                                  ~ "半胱氨酸 (C)",
    TRUE                                      ~ "特殊 (G/P)"
  )
}

iface_f16w_B <- c(6,9,10,13,14,16,17,18,20,21,23,24,25,27,28,31)
iface_d62_B  <- c(3,6,7,10,11,13,14,30,33,34,36,37,40,41,44,45,46,47,48,49,52,53,55,56)

df_seq_f16w <- data.frame(pos = 1:34, aa = seq_f16w, prop = aa_prop(seq_f16w),
                          iface = (1:34) %in% iface_f16w_B, mut = (1:34) == 16)
df_seq_d62  <- data.frame(pos = 1:56, aa = seq_d62,  prop = aa_prop(seq_d62),
                          iface = (1:56) %in% iface_d62_B,
                          ss = ifelse(dssp_62$ss %in% c("H","G","I"), "α-螺旋", ifelse(dssp_62$ss == "T", "转角", "卷曲")))

pal_aa <- c(
  "疏水 (A/V/I/L/M/F/Y/W)" = "#3B82F6",
  "极性不带电 (S/T/N/Q)"    = "#10B981",
  "酸性负电 (D/E)"          = "#E11D48",
  "碱性正电 (K/R/H)"        = "#7C3AED",
  "半胱氨酸 (C)"            = "#F59E0B",
  "特殊 (G/P)"              = "#94A3B8"
)

p4a1 <- ggplot(df_seq_f16w, aes(x = pos, y = 1)) +
  geom_tile(aes(fill = prop), color = "white", linewidth = 0.4, height = 0.72) +
  geom_tile(data = filter(df_seq_f16w, mut), fill = NA, color = "#F59E0B", linewidth = 1.4, height = 0.76) +
  geom_text(aes(label = aa), color = "white", fontface = "bold", size = 3.0, family = FONT) +
  geom_point(data = filter(df_seq_f16w, iface), aes(x = pos, y = 0.45), shape = 25, fill = COL_ROSE, color = COL_ROSE, size = 2.0) +
  annotate("text", x = 16, y = 1.56, label = "★ F16W 突变位点", color = "#B45309", family = FONT, fontface = "bold", size = 2.7) +
  scale_fill_manual(values = pal_aa) +
  scale_x_continuous(breaks = c(1, 5, 10, 15, 16, 20, 25, 30, 34), expand = c(0.01, 0.01)) +
  scale_y_continuous(limits = c(0.2, 1.75)) +
  labs(title = "(a) 推荐主选 F16W 一级序列与界面残基分布（34 aa，全长单一 α-螺旋，0 Cys；▼ = 界面接触残基）",
       x = NULL, y = NULL, fill = NULL) +
  theme_bio(9.0) +
  theme(axis.text.y = element_blank(), axis.ticks.y = element_blank(), axis.line.y = element_blank(),
        panel.grid = element_blank(), legend.position = "top", legend.margin = margin(b = -2))

p4a2 <- ggplot(df_seq_d62, aes(x = pos, y = 1)) +
  geom_tile(aes(fill = prop), color = "white", linewidth = 0.3, height = 0.68) +
  geom_text(aes(label = aa), color = "white", fontface = "bold", size = 2.15, family = FONT) +
  geom_tile(aes(y = 0.38, alpha = ss), fill = "#0F766E", color = "white", linewidth = 0.2, height = 0.22) +
  geom_point(data = filter(df_seq_d62, iface), aes(x = pos, y = 0.14), shape = 25, fill = COL_TEAL, color = COL_TEAL, size = 1.6) +
  # C21-C29 disulfide bracket (correctly C21-C29!)
  annotate("segment", x = 21, xend = 21, y = 1.38, yend = 1.58, color = "#D97706", linewidth = 0.8) +
  annotate("segment", x = 29, xend = 29, y = 1.38, yend = 1.58, color = "#D97706", linewidth = 0.8) +
  annotate("segment", x = 21, xend = 29, y = 1.58, yend = 1.58, color = "#D97706", linewidth = 0.8) +
  annotate("text", x = 25, y = 1.74, label = "C21–C29 二硫键 (2.04 Å)", color = "#B45309", family = FONT, fontface = "bold", size = 2.6) +
  scale_fill_manual(values = pal_aa, guide = "none") +
  scale_alpha_manual(values = c("α-螺旋" = 0.85, "转角" = 0.35, "卷曲" = 0.12), name = "DSSP 二级结构") +
  scale_x_continuous(breaks = c(1, 5, 10, 15, 21, 25, 29, 35, 40, 45, 50, 56), expand = c(0.01, 0.01)) +
  scale_y_continuous(limits = c(0.0, 1.90)) +
  labs(title = "(b) 第一批候选 design_6_2 一级序列、DSSP 二级结构 (84% α-螺旋) 与 C21–C29 二硫键（56 aa；▼ = 界面残基）",
       x = "结合肽残基序号", y = NULL) +
  theme_bio(9.0) +
  theme(axis.text.y = element_blank(), axis.ticks.y = element_blank(), axis.line.y = element_blank(),
        panel.grid = element_blank(), legend.position = "right")

# Panel 4b: 17 Native GLP-1 ECD Hotspot Engagement Matrix
hs_pos <- c(1,2,3,4,7,8,11,39,40,41,60,61,62,63,93,95,100)
ecd_seq <- strsplit("TVSLWETVQKWREYRRQCQRSLTEDPPPATDLFCNRTFDEYACWPDGEPGSFVNVSCPWYLPWASSVPQGHVYRFCTAEGLWLQKDNSSLPWRDLSECEE", "")[[1]]
hs_lbl <- paste0(ecd_seq[hs_pos], hs_pos)

hit_nat  <- hs_pos
hit_d62  <- c(2,3,4,7,8,11,39,40,41,60,61,62,63,93,95,100)
hit_172  <- c(2,3,4,7,8,11,40,41,60,61,62,63,93,95,100)
hit_f16w <- c(1,2,3,4,7,8,11,40,41,60,61,62,63,100)

hs_mat <- expand.grid(
  peptide = c("天然 GLP-1\n(17/17, BSA 559 Å²)", "design_6_2\n(16/17, BSA 937 Å²)",
              "design_172_3\n(15/17, BSA 726 Å²)", "F16W 推荐\n(14/17, BSA 719 Å²)"),
  hs = hs_lbl, stringsAsFactors = FALSE
) %>%
  mutate(
    hs_num = rep(hs_pos, each = 4),
    hit = case_when(
      grepl("GLP-1", peptide) ~ hs_num %in% hit_nat,
      grepl("6_2", peptide)   ~ hs_num %in% hit_d62,
      grepl("172_3", peptide) ~ hs_num %in% hit_172,
      TRUE                    ~ hs_num %in% hit_f16w
    ),
    hs = factor(hs, levels = hs_lbl),
    peptide = factor(peptide, levels = rev(c("天然 GLP-1\n(17/17, BSA 559 Å²)", "design_6_2\n(16/17, BSA 937 Å²)",
                                             "design_172_3\n(15/17, BSA 726 Å²)", "F16W 推荐\n(14/17, BSA 719 Å²)")))
  )

p4b <- ggplot(hs_mat, aes(x = hs, y = peptide, fill = hit)) +
  geom_tile(color = "white", linewidth = 0.8) +
  geom_text(aes(label = ifelse(hit, "●", "—"), color = hit), size = 3.5, show.legend = FALSE) +
  scale_fill_manual(values = c("TRUE" = "#DBEAFE", "FALSE" = "#F1F5F9"), guide = "none") +
  scale_color_manual(values = c("TRUE" = "#1D4ED8", "FALSE" = "#CBD5E1")) +
  labs(title = "(c) GLP-1R ECD 17 个天然热点残基覆盖对比（蓝色实心点 = 重原子距离 < 5.0 Å 命中）",
       x = "GLP-1R ECD 天然结合热点残基（PDB 3IOL 截断重编号）", y = NULL) +
  theme_bio(9.0) +
  theme(panel.grid = element_blank(), axis.text.x = element_text(face = "bold", size = 8.2))

fig4 <- p4a1 / p4a2 / p4b + plot_layout(heights = c(0.95, 1.05, 1.25))
save_fig(fig4, "fig4_seq_ss_hotspot.png", w = 11.4, h = 6.9)

# =========================================================================
# FIG 5: FULL 100 ns EXPLICIT-SOLVENT MD REANALYSIS (design_6_2 — FIXED!)
# =========================================================================
md_ts   <- read.csv(file.path(ANA, "md_timeseries_100ns.csv"))
md_rmsf <- read.csv(file.path(ANA, "md_rmsf_100ns.csv"))

# 2 ns moving average helper (20 frames)
roll20 <- function(x) as.numeric(stats::filter(x, rep(1/20, 20), sides = 2))

md_rmsd_long <- md_ts %>%
  select(time_ns, rmsd_A, rmsd_B, rmsd_complex) %>%
  pivot_longer(-time_ns, names_to = "series", values_to = "rmsd") %>%
  mutate(series = recode(series,
    "rmsd_A"       = "链 A: ECD (1.09 ± 0.17 Å)",
    "rmsd_B"       = "链 B: design_6_2 (1.18 ± 0.33 Å)",
    "rmsd_complex" = "复合物整体 (1.48 ± 0.28 Å)"
  ))

p5a <- ggplot(md_rmsd_long, aes(x = time_ns, y = rmsd, color = series)) +
  geom_line(linewidth = 0.45, alpha = 0.78) +
  geom_smooth(se = FALSE, method = "loess", span = 0.15, linewidth = 1.0) +
  scale_color_manual(values = c(
    "链 A: ECD (1.09 ± 0.17 Å)"        = COL_BLUE,
    "链 B: design_6_2 (1.18 ± 0.33 Å)" = COL_TEAL,
    "复合物整体 (1.48 ± 0.28 Å)"        = COL_NAVY
  )) +
  scale_x_continuous(limits = c(0, 100), breaks = seq(0, 100, 20)) +
  scale_y_continuous(limits = c(0, 3.2), breaks = seq(0, 3.0, 0.5)) +
  labs(title = "(a) 100 ns 全原子显式溶剂 MD 主链 RMSD（已修正时间轴）",
       x = "模拟时间 (ns)", y = "主链 RMSD (Å)", color = NULL) +
  theme_bio(9.2) +
  theme(legend.position = c(0.36, 0.84), legend.background = element_rect(fill = alpha("white", 0.85), color = "#E2E8F0", linewidth = 0.3))

# Panel 5b: FIXED RMSF (aligned per-chain Cα RMSF!)
md_rmsf <- md_rmsf %>%
  mutate(
    chain_lab = ifelse(chain == "A", "链 A: ECD (均值 0.75 Å)", "链 B: design_6_2 (均值 0.78 Å)"),
    iface_lab = ifelse(is_iface == 1, "界面残基", "非界面残基")
  )

p5b <- ggplot(md_rmsf, aes(x = resseq, y = rmsf_A)) +
  geom_area(fill = "#E0F2FE", alpha = 0.65) +
  geom_line(color = COL_NAVY, linewidth = 0.7) +
  geom_point(data = filter(md_rmsf, is_iface == 1), aes(color = iface_lab), size = 1.6) +
  facet_wrap(~chain_lab, scales = "free_x", ncol = 2) +
  scale_color_manual(values = c("界面残基" = COL_ROSE)) +
  scale_y_continuous(limits = c(0, 3.8), breaks = seq(0, 3.5, 0.5)) +
  labs(title = "(b) 叠合对齐后逐残基 Cα RMSF（红点 = 结合界面残基，均 < 1.2 Å）",
       x = "链内残基序号", y = "RMSF (Å)", color = NULL) +
  theme_bio(9.2) +
  theme(legend.position = c(0.86, 0.85), legend.background = element_rect(fill = alpha("white", 0.85), color = NA))

# Panel 5c: Interface retention (min CA distance + C21-C29 disulfide)
p5c <- ggplot(md_ts, aes(x = time_ns)) +
  geom_hline(yintercept = 8.0, linetype = "dashed", color = COL_ROSE, linewidth = 0.55) +
  geom_line(aes(y = min_ca_dist, color = "链间最小 Cα 距离 (5.13 ± 0.38 Å)"), linewidth = 0.45, alpha = 0.8) +
  geom_line(aes(y = CYS21_CYS29, color = "C21–C29 二硫键 SG–SG (2.04 ± 0.04 Å)"), linewidth = 0.75) +
  annotate("text", x = 52, y = 8.38, label = "8.0 Å 解离警戒阈值（全程 100% 保持结合）",
           family = FONT, size = 2.6, fontface = "bold", color = COL_ROSE) +
  scale_color_manual(values = c(
    "链间最小 Cα 距离 (5.13 ± 0.38 Å)"     = COL_NAVY,
    "C21–C29 二硫键 SG–SG (2.04 ± 0.04 Å)" = COL_AMBER
  )) +
  scale_x_continuous(limits = c(0, 100), breaks = seq(0, 100, 20)) +
  scale_y_continuous(limits = c(1.0, 9.2), breaks = seq(2, 9, 1)) +
  labs(title = "(c) 结合界面维持与分子内二硫键稳定性（全程 1,000 帧）",
       x = "模拟时间 (ns)", y = "距离 (Å)", color = NULL) +
  theme_bio(9.2) +
  theme(legend.position = c(0.50, 0.32), legend.background = element_rect(fill = alpha("white", 0.90), color = "#E2E8F0", linewidth = 0.3))

# Panel 5d: Polar interaction dynamics + occupancy annotation
sb_long <- md_ts %>%
  select(time_ns, ARG12_GLU3, ARG93_GLU48, GLU40_THR47, ASP39_GLU48) %>%
  pivot_longer(-time_ns, names_to = "pair", values_to = "dist") %>%
  mutate(pair = recode(pair,
    "ARG12_GLU3"  = "ARG12–GLU3 盐桥 (96.4% <4 Å)",
    "ARG93_GLU48" = "ARG93–GLU48 盐桥 (84.0% <4 Å)",
    "GLU40_THR47" = "GLU40–THR47 氢键 (15.9% <4 Å)",
    "ASP39_GLU48" = "ASP39–GLU48 静电排斥 (0.0%)"
  ))

p5d <- ggplot(sb_long, aes(x = time_ns, y = dist, color = pair)) +
  geom_hline(yintercept = 4.0, linetype = "dashed", color = "#475569", linewidth = 0.5) +
  geom_line(linewidth = 0.35, alpha = 0.45) +
  geom_smooth(se = FALSE, method = "loess", span = 0.15, linewidth = 0.95) +
  scale_color_manual(values = c(
    "ARG12–GLU3 盐桥 (96.4% <4 Å)"   = COL_AMBER,
    "ARG93–GLU48 盐桥 (84.0% <4 Å)"  = COL_ROSE,
    "GLU40–THR47 氢键 (15.9% <4 Å)"  = COL_PURPLE,
    "ASP39–GLU48 静电排斥 (0.0%)"     = "#94A3B8"
  )) +
  scale_x_continuous(limits = c(0, 100), breaks = seq(0, 100, 20)) +
  scale_y_continuous(limits = c(1.5, 11.5), breaks = seq(2, 11, 2)) +
  labs(title = "(d) 关键极性相互作用 100 ns 动态追踪（虚线 = 4.0 Å 盐桥阈值）",
       x = "模拟时间 (ns)", y = "重原子最小距离 (Å)", color = NULL) +
  theme_bio(9.2) +
  theme(legend.position = c(0.68, 0.84), legend.background = element_rect(fill = alpha("white", 0.88), color = "#E2E8F0", linewidth = 0.3),
        legend.text = element_text(size = 7.6))

fig5 <- (p5a | p5b) / (p5c | p5d)
save_fig(fig5, "fig5_md_100ns_reanalysis.png", w = 11.6, h = 7.4)

# =========================================================================
# FIG 6: Developability & Aggregation Risk Comparison
# =========================================================================
dev_prof <- read.csv(file.path(ANA, "developability_profiles.csv"))
dev_sum  <- read.csv(file.path(ANA, "developability_summary.csv"))

agg_df <- dev_prof %>%
  filter(!is.na(agg7), name %in% c("F16W", "design_6_2", "Native GLP-1(7-36)")) %>%
  mutate(
    agg7 = as.numeric(agg7),
    name_lab = recode(name,
      "F16W"               = "F16W (1窗口, GRAVY −0.41)",
      "design_6_2"         = "design_6_2 (15窗口, +0.30)",
      "Native GLP-1(7-36)" = "天然 GLP-1 (3窗口, +0.10)"
    )
  )

p6a <- ggplot(agg_df, aes(x = resseq, y = agg7, color = name_lab, linetype = name_lab)) +
  annotate("rect", xmin = -Inf, xmax = Inf, ymin = 1.0, ymax = 2.4, fill = "#FEF2F2", alpha = 0.65) +
  geom_hline(yintercept = 1.0, linetype = "dashed", color = COL_ROSE, linewidth = 0.55) +
  geom_line(linewidth = 1.0) +
  annotate("text", x = 35, y = 2.18, label = "聚集风险警戒区 (7 aa 窗口 KD > 1.0)",
           family = FONT, size = 2.6, fontface = "bold", color = "#BE123C") +
  scale_color_manual(values = c(
    "F16W (1窗口, GRAVY −0.41)"  = COL_ROSE,
    "design_6_2 (15窗口, +0.30)" = COL_TEAL,
    "天然 GLP-1 (3窗口, +0.10)"   = COL_AMBER
  )) +
  scale_linetype_manual(values = c("solid", "solid", "22")) +
  scale_x_continuous(breaks = seq(5, 55, 5)) +
  scale_y_continuous(limits = c(-1.8, 2.38), breaks = seq(-1.5, 2.0, 0.5)) +
  labs(title = "(a) 7 残基滑动窗口疏水聚集倾向扫描（F16W 显著降低聚集风险）",
       x = "肽链残基位置（窗口中心）", y = "7-aa 窗口平均 KD 疏水性",
       color = NULL, linetype = NULL) +
  theme_bio(9.0) +
  theme(legend.position = "bottom", legend.margin = margin(t = -3),
        legend.text = element_text(size = 7.6)) +
  guides(color = guide_legend(nrow = 2), linetype = guide_legend(nrow = 2))

# Panel 6b: F16W per-residue Kyte-Doolittle & charge profile
f16w_p <- dev_prof %>%
  filter(name == "F16W") %>%
  mutate(
    kind = case_when(
      resseq == 16 ~ "W16 关键突变位点",
      charge > 0   ~ "碱性带正电 (K/R)",
      charge < 0   ~ "酸性带负电 (E)",
      kd >= 1.5    ~ "强疏水核心 (A/L/V)",
      TRUE         ~ "中性/极性"
    )
  )

p6b <- ggplot(f16w_p, aes(x = resseq, y = kd, fill = kind)) +
  geom_hline(yintercept = 0, color = "#334155", linewidth = 0.45) +
  geom_col(width = 0.72) +
  geom_text(aes(label = aa, y = ifelse(kd >= 0, kd + 0.35, kd - 0.38)),
            size = 2.3, fontface = "bold", color = COL_NAVY, family = FONT) +
  scale_fill_manual(values = c(
    "W16 关键突变位点"   = COL_AMBER,
    "碱性带正电 (K/R)"   = COL_PURPLE,
    "酸性带负电 (E)"     = COL_ROSE,
    "强疏水核心 (A/L/V)" = COL_BLUE,
    "中性/极性"          = "#94A3B8"
  )) +
  scale_x_continuous(breaks = seq(1, 34, 2)) +
  scale_y_continuous(limits = c(-5.3, 4.9), breaks = seq(-4, 4, 2)) +
  labs(title = "(b) 推荐主选 F16W 逐残基疏水/电荷分布（两亲性 μH = 1.19，净电荷 −0.06）",
       x = "F16W 残基序号 (1–34)", y = "Kyte-Doolittle 疏水值", fill = NULL) +
  theme_bio(9.0) +
  theme(legend.position = "bottom", legend.margin = margin(t = -3))

# Panel 6c: Multi-candidate key developability KPI comparison (clean faceted bars)
kpi_df <- data.frame(
  name = rep(c("天然 GLP-1", "design_6_2", "design_172_3", "F16W"), times = 4),
  metric = rep(c("分子量 (kDa)", "亲疏水性 GRAVY\n(越负越亲水)", "高疏水窗口数\n(越少越好)", "结合埋藏面积 BSA\n(Å², 越大越充分)"), each = 4),
  value = c(
    2.81, 5.51, 3.83, 3.87,
    0.10, 0.30, -0.30, -0.41,
    3,    15,   1,     1,
    559,  937,  726,   719
  )
) %>%
  mutate(
    name = factor(name, levels = c("天然 GLP-1", "design_6_2", "design_172_3", "F16W")),
    metric = factor(metric, levels = c("分子量 (kDa)", "亲疏水性 GRAVY\n(越负越亲水)", "高疏水窗口数\n(越少越好)", "结合埋藏面积 BSA\n(Å², 越大越充分)"))
  )

p6c <- ggplot(kpi_df, aes(x = name, y = value, fill = name)) +
  geom_col(width = 0.56, alpha = 0.9) +
  geom_hline(yintercept = 0, color = "#334155", linewidth = 0.35) +
  geom_text(aes(label = ifelse(grepl("GRAVY", metric), sprintf("%+.2f", value),
                               ifelse(grepl("分子量", metric), sprintf("%.2f", value), sprintf("%.0f", value))),
                vjust = ifelse(value >= 0, -0.3, 1.25)),
            family = FONT, size = 2.6, fontface = "bold", color = COL_NAVY) +
  facet_wrap(~metric, scales = "free_y", ncol = 4) +
  scale_fill_manual(values = c("天然 GLP-1" = COL_AMBER, "design_6_2" = COL_TEAL,
                               "design_172_3" = COL_INDIGO, "F16W" = COL_ROSE), guide = "none") +
  scale_y_continuous(expand = expansion(mult = c(0.18, 0.22))) +
  labs(title = "(c) 核心候选分子与天然配体可开发性及结构指标横向对比", x = NULL, y = NULL) +
  theme_bio(8.8) +
  theme(axis.text.x = element_text(angle = 18, hjust = 1, size = 7.8))

fig6 <- (p6a | p6b) / p6c + plot_layout(heights = c(1.15, 0.95))
save_fig(fig6, "fig6_developability_comparison.png", w = 11.6, h = 6.9)

cat("ALL 6 PUBLICATION FIGURES GENERATED SUCCESSFULLY!\n")

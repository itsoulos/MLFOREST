# 1. ΠΛΗΡΗΣ ΚΑΘΑΡΙΣΜΟΣ ΜΝΗΜΗΣ ΚΑΙ ΠΑΡΑΘΥΡΩΝ
rm(list = ls())
graphics.off()

library(tidyverse)
library(readxl)
options(scipen = 999)

# 2. Ορισμός της Επιφάνειας Εργασίας ως φάκελος εργασίας
setwd("C:/Users/Konstandinos/Desktop")

# 3. Αυτόματος εντοπισμός και ανάγνωση του αρχείου dataearthquake (Excel ή CSV)
target_file <- list.files(pattern = "^dataearthquake\\.(xlsx|xls|csv)$", full.names = TRUE)[1]

if (is.na(target_file)) {
  stop("Δεν βρέθηκε το αρχείο dataearthquake στην Επιφάνεια Εργασίας! Ελέγξτε αν έχει άλλο όνομα.")
} else {
  cat("Φορτώθηκε επιτυχώς το αρχείο:", target_file, "\n")
  if (grepl("\\.csv$", target_file, ignore.case = TRUE)) {
    df_raw <- read.csv(target_file, check.names = FALSE)
  } else {
    df_raw <- read_excel(target_file)
  }
}

# 4. Προετοιμασία δεδομένων (επιλογή μόνο αριθμητικών στηλών)
df_num <- df_raw %>% select(where(is.numeric))
df_perc <- if(max(df_num, na.rm = TRUE) <= 1) df_num * 100 else df_num

# 5. Αυτόματος εντοπισμός του καλύτερου μοντέλου (χαμηλότερο Mean Error) ως Baseline
means <- colMeans(df_perc, na.rm = TRUE)
baseline_model <- names(which.min(means))

# 6. Friedman Test (με p < 0.0001)
friedman_res <- friedman.test(as.matrix(df_perc))
chi_sq <- round(friedman_res$statistic, 1)
p_friedman <- friedman_res$p.value
p_friedman_text <- ifelse(p_friedman < 0.0001, "p < 0.0001", paste0("p = ", round(p_friedman, 4)))

# 7. Υπολογισμός Average Ranks & Στατιστικών
ranks_matrix <- t(apply(df_perc, 1, rank))
avg_ranks <- colMeans(ranks_matrix)
all_models <- names(df_perc)

summary_table <- data.frame(Model = all_models) %>%
  rowwise() %>%
  mutate(
    Mean_Error = mean(df_perc[[Model]], na.rm = TRUE),
    SD_Error   = sd(df_perc[[Model]], na.rm = TRUE),
    Min_Error  = min(df_perc[[Model]], na.rm = TRUE),
    Max_Error  = max(df_perc[[Model]], na.rm = TRUE),
    Avg_Rank   = avg_ranks[Model],
    Mean_Diff  = Mean_Error - mean(df_perc[[baseline_model]], na.rm = TRUE),
    Wilcoxon_p = ifelse(Model == baseline_model, NA, 
                        wilcox.test(df_perc[[Model]], df_perc[[baseline_model]], paired = TRUE, exact = FALSE)$p.value),
    Paired_t_p = ifelse(Model == baseline_model, NA, 
                        t.test(df_perc[[Model]], df_perc[[baseline_model]], paired = TRUE)$p.value),
    Significance = case_when(
      Model == baseline_model ~ "",
      Paired_t_p < 0.001 ~ "***",
      Paired_t_p < 0.01  ~ "**",
      Paired_t_p < 0.05  ~ "*",
      TRUE               ~ "n.s."
    )
  ) %>%
  ungroup() %>%
  arrange(Mean_Error)

# 8. Δημιουργία & Αποθήκευση του Νέου Γραφήματος
plot_data <- summary_table %>%
  mutate(
    Model = factor(Model, levels = Model),
    mean_label = paste0(sprintf("%.2f", Mean_Error), "%"),
    Group = ifelse(Model == baseline_model, baseline_model, "Other models")
  )

color_palette <- setNames(c("#237829", "#8FA2AE"), c(baseline_model, "Other models"))

subtitle_text <- paste0("Friedman test: chi-squared = ", chi_sq, 
                        ", ", p_friedman_text, 
                        " | Significance markers show paired t-test vs. ", baseline_model)

p_earthquake <- ggplot(plot_data, aes(x = Model, y = Mean_Error, fill = Group)) +
  geom_col(color = "#333333", width = 0.55) +
  geom_errorbar(aes(ymin = Mean_Error - SD_Error, ymax = Mean_Error + SD_Error), 
                width = 0.18, color = "#333333", linewidth = 0.5) +
  geom_text(aes(y = Mean_Error + SD_Error + (max(Mean_Error)*0.07), label = mean_label), 
            size = 3.8, color = "#222222") +
  geom_text(aes(y = Mean_Error + SD_Error + (max(Mean_Error)*0.025), label = Significance), 
            fontface = "bold", size = 3.8, color = "#111111") +
  scale_fill_manual(values = color_palette) +
  scale_y_continuous(limits = c(0, max(plot_data$Mean_Error + plot_data$SD_Error) * 1.15), 
                     expand = c(0, 0)) +
  labs(
    title = subtitle_text,
    y = "Mean classification error [%] ± SD",
    x = "",
    fill = ""
  ) +
  theme_minimal(base_size = 13) +
  theme(
    plot.title = element_text(size = 9.5, color = "#333333", hjust = 0.5, margin = margin(b = 10)),
    axis.title.y = element_text(face = "bold", color = "#333333", margin = margin(r = 10)),
    axis.text = element_text(color = "#555555", size = 11),
    panel.grid.major.x = element_blank(),
    panel.grid.minor = element_blank(),
    legend.position = "top",
    legend.text = element_text(size = 11)
  )

dev.new()
print(p_earthquake)
ggsave("dataearthquake_chart.png", plot = p_earthquake, width = 8, height = 6.5, dpi = 300, bg = "white")
amd <- read.csv("./content/post/2025-06-29-the-amd-epyc-chips-for-home-servers/amd_epyc_specs.csv")
library(magrittr)
library(dplyr)

amd %>% 
	mutate(across(c(max_boost, base_clock, L3_cache, tdp), ~gsub(" GHz| MB|W", "", .x))) %>% 
	mutate(across(cores:msrp, ~as.numeric(.x))) %>% 
	mutate(series = as.character(series)) %>% 
	rename(max_boost_GHz = max_boost) %>% 
	rename(base_clock_GHz = base_clock) %>% 
	rename(L3_cache_MB = L3_cache) %>% 
	rename(tdp_watts = tdp) %>% 
	rename(msrp_dollar = msrp) %>% 
	rename(passmark_score = performance) %>% 
	mutate(perf_per_dollar = passmark_score / msrp_dollar) %>% 
	mutate(brand = "amd", .before = series) -> amd_clean
# intel
intel <- read.csv("./content/post/2025-06-29-the-amd-epyc-chips-for-home-servers/intel_xeon_specs.csv")

intel %>% 
	mutate(brand = "intel", .before = model) %>% 
	mutate(series = "E-2400", .before = model) %>% 
	mutate(across(passmark_score, ~gsub(",", "", .x))) %>% 
	mutate(across(c(passmark_score, perf_per_dollar), ~as.numeric(.x)))-> intel_clean

tbl_chips <- dplyr::bind_rows(amd_clean, intel_clean) %>% 
	select(-perf_per_dollar)
file <- here::here(
	"content", 
	"post", 
	"2025-06-29-the-amd-epyc-chips-for-home-servers",
	"tbl_chips.rds"
)
saveRDS(tbl_chips, file = file)
		   	
chips <- dplyr::bind_rows(amd_clean, intel_clean) %>% 
	mutate(label = paste0(brand, " | ", model), .before = cores) %>% 
	mutate(watts_per_dollar = tdp_watts / msrp_dollar) %>% 
	select(brand, series, label, perf_per_dollar, watts_per_dollar) %>% 
	mutate(
		# Scale performance score (higher is better)
		perf_score = round(
			(perf_per_dollar - min(perf_per_dollar, na.rm = TRUE)) /
				(max(perf_per_dollar, na.rm = TRUE) - min(perf_per_dollar, na.rm = TRUE)) * 100
		),
		
		# Scale power efficiency score (lower is better, so we subtract from 1)
		power_efficiency_score = round(
			(1 - (watts_per_dollar - min(watts_per_dollar, na.rm = TRUE)) /
			 	(max(watts_per_dollar, na.rm = TRUE) - min(watts_per_dollar, na.rm = TRUE))) * 100
		)
	) %>% 
	select(brand, series, label, perf_score, power_efficiency_score)
file <- here::here(
	"content", 
	"post", 
	"2025-06-29-the-amd-epyc-chips-for-home-servers",
	"amd_intel_chips.rds"
)
saveRDS(chips, file = file)
library(ggrepel)
chips %>% 
	ggplot() +
	aes(perf_score, power_efficiency_score, group = brand, color = brand) +
	geom_point() +
	geom_label_repel(
		aes(label = label),
		size = 3.5,           # Font size for the label
		box.padding = 0.5,    # Space between the label box and the point
		max.overlaps = Inf    # Ensure all labels are shown
	) +
	scale_color_manual(values = c("#C87A8A", "#00A396")) +
	coord_fixed(ratio = 1) +
	theme_minimal() +
	labs(title = "AMD Versus Intel Server Chips",
		 x = "Performance Score",
		 y = "Energy Efficiency",
		 color = "Brand"
	)
filename <- here::here(
  "content", 
  "post", 
  "2025-06-29-the-amd-epyc-chips-for-home-servers",
  "amd_versus_intel_server_chips.svg"
)
filename
ggsave(filename = filename,
	   	width = 8,
	   height = 6,
	   units = "in"
)

amd_clean %>% 
	ggplot() +
	aes(msrp_dollar, passmark_score, group = series, color = series) +
	geom_point() +
	geom_label_repel(
		aes(label = model),
		size = 3.5,           # Font size for the label
		box.padding = 0.5,    # Space between the label box and the point
		max.overlaps = Inf    # Ensure all labels are shown
	) +
	scale_y_continuous(labels = scales::label_comma()) +
	labs(title = "AMD EPYC Series 4004 and 4005",
		 y = "Passmark Score",
		 x = "Cost (MSRP)",
		 color = "Series"
	) + 
	theme_minimal() + 
	scale_color_manual(values = c("#C87A8A", "#6B9D59")) +
	annotate(geom = "label", y = 66000, x = 399, 
			 label = "4564P\nNewegg\n$399", 
			 fontface = "bold",
			 color = "#C87A8A",
			 label.size = 1
			 )
filename <- here::here(
	"content", 
	"post", 
	"2025-06-29-the-amd-epyc-chips-for-home-servers",
	"amd_epyc_series_4004_4005.svg"
)
ggsave(filename = filename,
	   height = 6,
	   width = 8,
	   units = "in"
)

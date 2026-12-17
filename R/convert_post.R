# Convert a rendered blogdown post bundle into a Quarto post.
# Usage: Rscript R/convert_post.R <hugo post dir> <quarto posts dir>
# Uses the already-rendered index.html, so no R code is re-run.

args <- commandArgs(trailingOnly = TRUE)
src <- normalizePath(args[1])
out_root <- args[2]

html <- list.files(src, pattern = "^index(\\.en)?\\.html$", full.names = TRUE)
md <- file.path(src, "index.md")
input <- if (length(html)) html[1] else md
lines <- readLines(input, warn = FALSE, encoding = "UTF-8")

fences <- which(lines == "---")
fm <- yaml::yaml.load(paste(lines[(fences[1] + 1):(fences[2] - 1)], collapse = "\n"))
body <- lines[-(1:fences[2])]
body <- gsub("{{< blogdown/postref >}}", "", body, fixed = TRUE)

deps <- NULL
if (length(html)) {
  # widget scripts and styles go into one raw HTML block
  is_dep <- grepl("^<(script src|link href)=", body)
  if (any(is_dep)) deps <- c("```{=html}", body[is_dep], "```", "")
  body <- body[!is_dep]
  filter <- file.path(dirname(sub("^--file=", "", grep("^--file=", commandArgs(), value = TRUE))), "hugo.lua")
  tmp <- tempfile(fileext = ".html")
  writeLines(body, tmp, useBytes = TRUE)
  body <- system2("pandoc", c("-f", "html+raw_html", "-t", "markdown+raw_html",
                              "--wrap=none", "--lua-filter", filter, tmp), stdout = TRUE)
  # blogdown's own table of contents; Quarto builds one
  toc <- grep("^::: \\{#TOC\\}", body)
  if (length(toc)) {
    end <- toc + which(body[(toc + 1):length(body)] == ":::")[1]
    body <- body[-(toc:end)]
  }
}

# Hugo shortcodes Quarto would choke on
body <- body[!grepl("^\\{\\{< table_of_contents >\\}\\}$", body)]
body <- sub('^\\{\\{% gist \\\\?"([^"\\\\]+)\\\\?" \\\\?"([0-9a-f]+)\\\\?" %\\}\\}$',
            '<script src="https://gist.github.com/\\1/\\2.js"></script>', body)

slug <- fm$slug
# Hugo falls back to the title when slug is empty
if (!length(slug)) slug <- gsub("^-|-$", "", gsub("[^a-z0-9]+", "-", tolower(fm$title)))
date <- as.Date(fm$date)
header <- fm$header
image <- if (!is.null(header$image)) sub("^\\./", "", header$image)

new_fm <- list(
  title = fm$title,
  author = fm$author,
  date = format(date),
  description = fm$summary,
  categories = unique(c(fm$categories, fm$tags)),
  image = image,
  `image-alt` = header$alt,
  aliases = list(paste0("/", format(date, "%Y/%m/%d"), "/", slug, "/")),
  # files Quarto can't see as links (widget iframes, raw HTML)
  resources = list("*_files/**", "*.png", "*.jpg", "*.jpeg", "*.gif", "*.svg"),
  engine = "markdown",
  draft = if (isTRUE(fm$draft) || identical(fm$draft, "yes")) TRUE
)
new_fm <- Filter(Negate(is.null), new_fm)

lead <- if (!is.null(image)) {
  c(sprintf('![%s](%s){fig-alt="%s"}', header$caption %||% "", image,
            gsub('"', "'", header$alt %||% "")), "")
}

dest <- file.path(out_root, basename(src))
dir.create(dest, recursive = TRUE, showWarnings = FALSE)
keep <- setdiff(grep("_cache$", list.files(src), value = TRUE, invert = TRUE),
                c(basename(input), "index.Rmd", "index.en.Rmd", "index.md",
                  "packages.bib", "index.html", "index.en.html"))
file.copy(file.path(src, keep), dest, recursive = TRUE)
writeLines(c("---", sub("\n$", "", yaml::as.yaml(new_fm)), "---", "", deps, lead, body),
           file.path(dest, "index.qmd"), useBytes = TRUE)
cat("converted", basename(src), "\n")

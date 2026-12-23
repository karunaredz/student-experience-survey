# Install the R packages the analysis uses.  Rscript R/packages.R
pkgs <- c("survey", "psych", "lavaan", "jsonlite", "testthat")
missing <- setdiff(pkgs, rownames(installed.packages()))
if (length(missing)) install.packages(missing, repos = "https://cloud.r-project.org")
invisible(lapply(pkgs, function(p) cat(p, as.character(packageVersion(p)), "\n")))

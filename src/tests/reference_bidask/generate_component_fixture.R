# Component oracles from unmodified author ohlc.R at the commit in PROVENANCE.md.
# Run from repo root: Rscript src/tests/reference_bidask/generate_component_fixture.R
# Optional arguments: input CSV and output CSV, also used by --r-reference.
library(data.table)
setDTthreads(1)
root <- "src/tests/reference_bidask"
for (f in c("utils.R", "ohlc.R")) source(file.path(root, f))
args <- commandArgs(trailingOnly=TRUE)
input <- if(length(args)>=1) args[1] else file.path(root, "monthly_inputs.csv")
destination <- if(length(args)>=2) args[2] else file.path(root, "component_expected.csv")
x <- read.csv(input)
methods <- c("OHL", "CHL", "OHLC", "CHLO")
output <- lapply(split(x, x$case), function(d) {
  d <- d[order(d$position), ]
  estimates <- OHLC(d$open, d$high, d$low, d$close, nrow(d), methods, TRUE, TRUE)
  values <- lapply(estimates, function(v) tail(v, 1))
  names(values) <- paste0(tolower(methods), "_signed")
  cbind(data.frame(case=d$case[1]), as.data.frame(values))
})
write.table(do.call(rbind, output), destination,
            sep=",", row.names=FALSE, na="NA", quote=FALSE)

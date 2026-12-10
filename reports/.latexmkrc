# Portable report defaults; all output stays in the staged OUTPUT_DIR/report.
$pdf_mode = 1;
$pdflatex = 'pdflatex -interaction=nonstopmode -halt-on-error -file-line-error %O %S';
$max_repeat = 5;

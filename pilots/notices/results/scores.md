106 pages from 63 documents, 4423 reference lines.

| Images | Model | Cleanup | CER | WER | Akshara error rate |
|---|---|---|---|---|---|
| clean | kan | no | 2.31% | 9.81% | 3.56% |
| clean | kan | yes | 2.07% | 8.35% | 2.75% |
| clean | kan_ft_ofl4 | no | 1.74% | 6.92% | 2.32% |
| clean | kan_ft_ofl4 | yes | 1.74% | 6.91% | 2.32% |
| scan | kan | no | 4.64% | 14.27% | 6.06% |
| scan | kan | yes | 4.47% | 13.26% | 5.49% |
| scan | kan_ft_ofl4 | no | 4.01% | 11.61% | 4.88% |
| scan | kan_ft_ofl4 | yes | 4.00% | 11.60% | 4.88% |

Stock `kan` minus `kan_ft_ofl4` in CER points, 95% interval from resampling documents:

- clean: +0.56 (+0.32 to +0.86)
- clean+cleanup: +0.33 (+0.13 to +0.56)
- scan: +0.64 (+0.31 to +0.99)
- scan+cleanup: +0.47 (+0.19 to +0.77)

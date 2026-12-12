106 pages from 63 documents, 4423 reference lines.

| Images | Model | Cleanup | CER | WER | Akshara error rate |
|---|---|---|---|---|---|
| clean | kan | no | 2.31% | 9.81% | 3.56% |
| clean | kan | yes | 2.07% | 8.35% | 2.75% |
| clean | kan_ft_ofl4 | no | 1.74% | 6.92% | 2.32% |
| clean | kan_ft_ofl4 | yes | 1.74% | 6.91% | 2.32% |
| clean | kan_ft_gov1 | no | 1.42% | 5.31% | 1.79% |
| clean | kan_ft_gov1 | yes | 1.42% | 5.31% | 1.79% |
| scan | kan | no | 4.64% | 14.27% | 6.06% |
| scan | kan | yes | 4.47% | 13.26% | 5.49% |
| scan | kan_ft_ofl4 | no | 4.01% | 11.61% | 4.88% |
| scan | kan_ft_ofl4 | yes | 4.00% | 11.60% | 4.88% |
| scan | kan_ft_gov1 | no | 3.24% | 9.03% | 3.84% |
| scan | kan_ft_gov1 | yes | 3.24% | 9.03% | 3.84% |

Differences in CER points, 95% interval from resampling documents:

- `kan` minus `kan_ft_ofl4`, clean: +0.56 (+0.32 to +0.86)
- `kan` minus `kan_ft_ofl4`, clean+cleanup: +0.33 (+0.13 to +0.56)
- `kan` minus `kan_ft_ofl4`, scan: +0.64 (+0.31 to +0.99)
- `kan` minus `kan_ft_ofl4`, scan+cleanup: +0.47 (+0.19 to +0.77)
- `kan_ft_ofl4` minus `kan_ft_gov1`, clean: +0.33 (+0.18 to +0.49)
- `kan_ft_ofl4` minus `kan_ft_gov1`, clean+cleanup: +0.33 (+0.18 to +0.49)
- `kan_ft_ofl4` minus `kan_ft_gov1`, scan: +0.76 (+0.55 to +0.98)
- `kan_ft_ofl4` minus `kan_ft_gov1`, scan+cleanup: +0.76 (+0.55 to +0.98)

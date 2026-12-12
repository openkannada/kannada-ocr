68 pages from 20 documents, 281 reference lines.

| Images | Model | Cleanup | CER | WER | Akshara error rate |
|---|---|---|---|---|---|
| scan | kan | no | 3.39% | 12.44% | 4.55% |
| scan | kan | yes | 3.15% | 10.71% | 3.76% |
| scan | kan_ft_ofl4 | no | 2.71% | 9.04% | 3.28% |
| scan | kan_ft_ofl4 | yes | 2.71% | 9.04% | 3.28% |
| scan | kan_ft_gov1 | no | 2.57% | 8.29% | 3.12% |
| scan | kan_ft_gov1 | yes | 2.57% | 8.29% | 3.12% |

Differences in CER points, 95% interval from resampling documents:

- `kan` minus `kan_ft_ofl4`, scan: +0.68 (+0.29 to +1.25)
- `kan` minus `kan_ft_ofl4`, scan+cleanup: +0.44 (+0.16 to +0.84)
- `kan_ft_ofl4` minus `kan_ft_gov1`, scan: +0.14 (-0.06 to +0.33)
- `kan_ft_ofl4` minus `kan_ft_gov1`, scan+cleanup: +0.14 (-0.06 to +0.33)

68 pages from 20 documents, 284 reference lines.

| Images | Model | Cleanup | CER | WER | Akshara error rate |
|---|---|---|---|---|---|
| scan | kan | no | 3.38% | 12.44% | 4.55% |
| scan | kan | yes | 3.15% | 10.72% | 3.76% |
| scan | kan_ft_ofl4 | no | 2.70% | 9.00% | 3.27% |
| scan | kan_ft_ofl4 | yes | 2.70% | 9.00% | 3.27% |
| scan | kan_ft_gov1 | no | 2.56% | 8.25% | 3.10% |
| scan | kan_ft_gov1 | yes | 2.56% | 8.25% | 3.10% |

Differences in CER points, 95% interval from resampling documents:

- `kan` minus `kan_ft_ofl4`, scan: +0.68 (+0.29 to +1.25)
- `kan` minus `kan_ft_ofl4`, scan+cleanup: +0.45 (+0.17 to +0.84)
- `kan_ft_ofl4` minus `kan_ft_gov1`, scan: +0.14 (-0.06 to +0.33)
- `kan_ft_ofl4` minus `kan_ft_gov1`, scan+cleanup: +0.14 (-0.06 to +0.33)

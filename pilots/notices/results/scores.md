106 pages from 63 documents, 4423 reference lines.

| Images | Model | Cleanup | CER | WER | Akshara error rate |
|---|---|---|---|---|---|
| clean | kan | no | 2.33% | 9.88% | 3.58% |
| clean | kan | yes | 2.12% | 8.61% | 2.91% |
| clean | kan_ft_ofl4 | no | 1.75% | 6.95% | 2.33% |
| clean | kan_ft_ofl4 | yes | 1.74% | 6.91% | 2.31% |
| scan | kan | no | 4.65% | 14.34% | 6.08% |
| scan | kan | yes | 4.50% | 13.42% | 5.60% |
| scan | kan_ft_ofl4 | no | 4.02% | 11.71% | 4.90% |
| scan | kan_ft_ofl4 | yes | 4.00% | 11.63% | 4.88% |

Stock `kan` minus `kan_ft_ofl4` in CER points, 95% interval from resampling documents:

- clean: +0.58 (+0.34 to +0.87)
- clean+cleanup: +0.38 (+0.17 to +0.62)
- scan: +0.63 (+0.31 to +1.00)
- scan+cleanup: +0.51 (+0.21 to +0.82)

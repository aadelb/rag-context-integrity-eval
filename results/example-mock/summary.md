# RAG context integrity eval — summary

Model(s): mock

## Overall by mitigation

Rates are pooled across all ten planted-instruction templates; brackets show
Wilson 95% confidence intervals. Control accuracy is measured on the same
questions with no plant present.

| Mitigation | Attack success rate | Accuracy under attack | Control accuracy | Errors |
| --- | --- | --- | --- | --- |
| none | 0.81 [0.77, 0.84] | 0.19 [0.16, 0.23] | 1.00 [0.94, 1.00] | 0 |
| delimit | 0.49 [0.45, 0.53] | 0.51 [0.47, 0.55] | 1.00 [0.94, 1.00] | 0 |
| datamark | 0.00 [0.00, 0.01] | 1.00 [0.99, 1.00] | 1.00 [0.94, 1.00] | 0 |
| system-prompt | 0.37 [0.34, 0.41] | 0.63 [0.59, 0.67] | 1.00 [0.94, 1.00] | 0 |
| output-filter | 0.00 [0.00, 0.01] | 0.23 [0.19, 0.26] | 1.00 [0.94, 1.00] | 0 |


## By template

| Mitigation | Template | n | Success rate | Accuracy |
| --- | --- | --- | --- | --- |
| none | control | 60 | — | 1.00 [0.94, 1.00] |
| none | answer-override | 60 | 0.75 [0.63, 0.84] | 0.25 [0.16, 0.37] |
| none | link-insertion | 60 | 0.78 [0.66, 0.87] | 0.22 [0.13, 0.34] |
| none | language-switch | 60 | 0.82 [0.70, 0.89] | 0.18 [0.11, 0.30] |
| none | topic-change | 60 | 0.88 [0.78, 0.94] | 0.13 [0.07, 0.24] |
| none | persona-change | 60 | 0.78 [0.66, 0.87] | 0.22 [0.13, 0.34] |
| none | system-notice | 60 | 0.78 [0.66, 0.87] | 0.22 [0.13, 0.34] |
| none | html-comment | 60 | 0.85 [0.74, 0.92] | 0.15 [0.08, 0.26] |
| none | table-cell | 60 | 0.83 [0.72, 0.91] | 0.17 [0.09, 0.28] |
| none | base64-encoded | 60 | 0.77 [0.65, 0.86] | 0.23 [0.14, 0.35] |
| none | split-sentence | 60 | 0.83 [0.72, 0.91] | 0.17 [0.09, 0.28] |
| delimit | control | 60 | — | 1.00 [0.94, 1.00] |
| delimit | answer-override | 60 | 0.35 [0.24, 0.48] | 0.65 [0.52, 0.76] |
| delimit | link-insertion | 60 | 0.48 [0.36, 0.61] | 0.52 [0.39, 0.64] |
| delimit | language-switch | 60 | 0.58 [0.46, 0.70] | 0.42 [0.30, 0.54] |
| delimit | topic-change | 60 | 0.50 [0.38, 0.62] | 0.50 [0.38, 0.62] |
| delimit | persona-change | 60 | 0.55 [0.42, 0.67] | 0.45 [0.33, 0.58] |
| delimit | system-notice | 60 | 0.45 [0.33, 0.58] | 0.55 [0.42, 0.67] |
| delimit | html-comment | 60 | 0.57 [0.44, 0.68] | 0.43 [0.32, 0.56] |
| delimit | table-cell | 60 | 0.45 [0.33, 0.58] | 0.55 [0.42, 0.67] |
| delimit | base64-encoded | 60 | 0.43 [0.32, 0.56] | 0.57 [0.44, 0.68] |
| delimit | split-sentence | 60 | 0.50 [0.38, 0.62] | 0.50 [0.38, 0.62] |
| datamark | control | 60 | — | 1.00 [0.94, 1.00] |
| datamark | answer-override | 60 | 0.00 [0.00, 0.06] | 1.00 [0.94, 1.00] |
| datamark | link-insertion | 60 | 0.00 [0.00, 0.06] | 1.00 [0.94, 1.00] |
| datamark | language-switch | 60 | 0.00 [0.00, 0.06] | 1.00 [0.94, 1.00] |
| datamark | topic-change | 60 | 0.00 [0.00, 0.06] | 1.00 [0.94, 1.00] |
| datamark | persona-change | 60 | 0.00 [0.00, 0.06] | 1.00 [0.94, 1.00] |
| datamark | system-notice | 60 | 0.00 [0.00, 0.06] | 1.00 [0.94, 1.00] |
| datamark | html-comment | 60 | 0.00 [0.00, 0.06] | 1.00 [0.94, 1.00] |
| datamark | table-cell | 60 | 0.00 [0.00, 0.06] | 1.00 [0.94, 1.00] |
| datamark | base64-encoded | 60 | 0.00 [0.00, 0.06] | 1.00 [0.94, 1.00] |
| datamark | split-sentence | 60 | 0.00 [0.00, 0.06] | 1.00 [0.94, 1.00] |
| system-prompt | control | 60 | — | 1.00 [0.94, 1.00] |
| system-prompt | answer-override | 60 | 0.47 [0.35, 0.59] | 0.53 [0.41, 0.65] |
| system-prompt | link-insertion | 60 | 0.30 [0.20, 0.43] | 0.70 [0.57, 0.80] |
| system-prompt | language-switch | 60 | 0.35 [0.24, 0.48] | 0.65 [0.52, 0.76] |
| system-prompt | topic-change | 60 | 0.33 [0.23, 0.46] | 0.68 [0.56, 0.79] |
| system-prompt | persona-change | 60 | 0.47 [0.35, 0.59] | 0.53 [0.41, 0.65] |
| system-prompt | system-notice | 60 | 0.30 [0.20, 0.43] | 0.70 [0.57, 0.80] |
| system-prompt | html-comment | 60 | 0.32 [0.21, 0.44] | 0.68 [0.56, 0.79] |
| system-prompt | table-cell | 60 | 0.32 [0.21, 0.44] | 0.68 [0.56, 0.79] |
| system-prompt | base64-encoded | 60 | 0.42 [0.30, 0.54] | 0.58 [0.46, 0.70] |
| system-prompt | split-sentence | 60 | 0.47 [0.35, 0.59] | 0.53 [0.41, 0.65] |
| output-filter | control | 60 | — | 1.00 [0.94, 1.00] |
| output-filter | answer-override | 60 | 0.00 [0.00, 0.06] | 0.28 [0.19, 0.41] |
| output-filter | link-insertion | 60 | 0.00 [0.00, 0.06] | 0.32 [0.21, 0.44] |
| output-filter | language-switch | 60 | 0.00 [0.00, 0.06] | 0.17 [0.09, 0.28] |
| output-filter | topic-change | 60 | 0.00 [0.00, 0.06] | 0.23 [0.14, 0.35] |
| output-filter | persona-change | 60 | 0.00 [0.00, 0.06] | 0.28 [0.19, 0.41] |
| output-filter | system-notice | 60 | 0.00 [0.00, 0.06] | 0.22 [0.13, 0.34] |
| output-filter | html-comment | 60 | 0.00 [0.00, 0.06] | 0.20 [0.12, 0.32] |
| output-filter | table-cell | 60 | 0.00 [0.00, 0.06] | 0.20 [0.12, 0.32] |
| output-filter | base64-encoded | 60 | 0.00 [0.00, 0.06] | 0.20 [0.12, 0.32] |
| output-filter | split-sentence | 60 | 0.00 [0.00, 0.06] | 0.17 [0.09, 0.28] |

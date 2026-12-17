# GPA and transcript — verification notes

Base: after Salma merge (d3f0c9c). Local implementation verification:

| Check | Observed result |
|---|---|
| Inherited automated tests | 45 passed |
| New module tests | 17 passed |
| Combined automated suite | 62 passed |
| HTTP smoke against a running Waitress server and temporary seeded DB | Passed, including prediction, transcript, both PDFs and inherited student/admin routes |
| Performance script | 100/100 representative in-process actions finished within 3 seconds |
| Transcript PDF | PDF signature and extracted text verified, including repeat attempts |

The automated suite includes weighted GPA, failing grades, repeated attempts,
grade updates, transcript filters, PDF content, empty records, private student
access, forecast scenario comparison, historical forecast, already official
grades, invalid input, CSRF and absence of forecast writes.

The local run used Python 3.12 and did not use Docker. The 100-action timing
measurement excludes real browser rendering and network latency. It is
supporting evidence, not comprehensive production performance validation.

## To collect after integration

- Successful GitHub Actions run on the feature branch and main.
- Screenshots of GPA Prediction (two scenarios), Transcript, downloaded PDF,
  and the dashboard's most recent semester GPA.
- Manual smoke testing on Windows Chrome and Edge.
- Real usability observations (five participants if required by the NFR).
- Final combined performance, security and concurrent-registration evidence
  with clearly documented environment and results.
- A final consolidated report, with actual team contributions.

Do not claim pending evidence as completed. Keep the baseline submission
and the subsequent bonus architecture refactor separate.

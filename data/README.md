# Public data sources

Raw files are stored in `data/raw/ons/<release-date>/`.

| Release | ONS source | Local file |
| --- | --- | --- |
| 17 November 2026 | [X02 Labour Force Survey flows][x02], Labour market flows SA sheet | `2026-11-17/x02nov2026.xls` |
| 17 November 2026 | [AP2Y UK vacancies][ap2y], calendar-quarter series | `2026-11-17/ap2y.csv` |
| 17 November 2026 | [A06 SA education and labour-market status][a06], People sheet, ages 16–24 | `2026-11-17/a06sanov2026.xls` |
| 23 November 2026 | [LEED payroll flows][leed], seasonally adjusted tables 1a, 2a, and 2b | `2026-11-23/labourmarketdynamicsleed.xlsx` |

[x02]: https://www.ons.gov.uk/employmentandlabourmarket/peopleinwork/employmentandemployeetypes/datasets/labourforcesurveyflowsestimatesx02/current
[ap2y]: https://www.ons.gov.uk/employmentandlabourmarket/peopleinwork/employmentandemployeetypes/timeseries/ap2y/lms
[a06]: https://www.ons.gov.uk/employmentandlabourmarket/peopleinwork/employmentandemployeetypes/datasets/educationalstatusandlabourmarketstatusforpeopleagedfrom16to24seasonallyadjusteda06sa/current
[leed]: https://www.ons.gov.uk/employmentandlabourmarket/peopleinwork/employmentandemployeetypes/datasets/jobhiresseparationsandjobtojobflowsfromleedsummarystatisticsuk

X02 transition rates divide each seasonally adjusted flow by the total number in
its origin state across all destinations, including people who stay in that
state. The rates cover ages 16–64. The published job-to-job rate covers ages
16–69. The workbook flags weighting discontinuities in 2012 and 2019.

LEED rates are the published monthly percentages. All-job measures count
worker–firm matches. Main-job measures track entry from outside PAYE payroll,
exit from payroll, and moves between employers. Job-to-job moves include gaps of
up to two months. People outside PAYE may be self-employed, unemployed, or
outside the labour force.

The rates by age use the preceding and current payroll stocks within each age
band as denominators. The entry rates measure hires relative to the payroll
stock. A hire from outside payroll may include someone who has previously held
a job.

The A06 analysis uses the published levels and rates for people aged 16–24 in
and outside full-time education, both sexes combined. Calendar-quarter averages
use four non-overlapping observations. The unemployment rate uses the labour
force within each group. Employment and inactivity rates use the whole group.
A06 flags a break from reweighting in 2019 Q1. The report's A06 chart and
benchmarks start in 2019. The cleaned A06 series includes earlier quarters.

The table reports unweighted period averages. The latest LFS and vacancy window
is 2025 Q4 through 2026 Q3. The latest payroll window is March 2025 through
February 2026. The sensitivity column omits 2026 Q2 from the LFS window because
the [ONS found reduced precision in the linked survey sample][quality].

[quality]: https://www.ons.gov.uk/employmentandlabourmarket/peopleinwork/employmentandemployeetypes/articles/labourforcesurveyqualityupdate/october2026

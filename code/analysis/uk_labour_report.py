import base64
import re
from datetime import date
from html import escape
from pathlib import Path
from string import Template

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
from python_calamine import CalamineWorkbook

from uk_labour_flows import (
    EXIT,
    FROM_UNEMPLOYMENT,
    QUARTER_START,
    RAW,
    RESULTS,
    ROOT,
    SWITCH,
    VACANCIES,
    average,
    lfs_flows,
    line,
    main as build_flows,
    write_series,
)

RELEASE = date(2026, 11, 17)
A06 = RAW / RELEASE.isoformat() / "a06sanov2026.xls"
CURRENT_START = date(2025, 10, 1)
CURRENT_END = date(2026, 7, 1)

EMPLOYMENT = "Employment rate (%)"
UNEMPLOYMENT = "Unemployment rate (%)"
INACTIVITY = "Inactivity rate (%)"
POPULATION = "Population (thousands)"
IN_EDUCATION = "In full-time education"
OUT_OF_EDUCATION = "Outside full-time education"
ALL_YOUTH = "All aged 16–24"

# ONS series identifiers from the People sheet, both sexes aged 16–24.
A06_SERIES = {
    ALL_YOUTH: ("JN5R", "MGUQ", "MGVF", "MGVU", "AIVZ", "MGWY", "AIYL"),
    IN_EDUCATION: ("JN62", "AGNT", "AGOU", "AGPV", "AIXB", "AIYC", "AIZD"),
    OUT_OF_EDUCATION: ("JN6B", "AGNJ", "AGOL", "AGPM", "AIWI", "AIXT", "AIYU"),
}
A06_MEASURES = (
    POPULATION, "Employed (thousands)", "Unemployed (thousands)", "Inactive (thousands)",
    EMPLOYMENT, UNEMPLOYMENT, INACTIVITY,
)


def read_a06():
    with CalamineWorkbook.from_path(A06) as book:
        rows = book.get_sheet_by_name("People").to_python()
    if rows[1][1] != RELEASE:
        raise ValueError(f"Expected the A06 release dated {RELEASE}")
    ids = next(row for row in rows if row[0] == "Dataset identifier code")
    groups = {group: [ids.index(code) for code in codes] for group, codes in A06_SERIES.items()}
    data = {group: {} for group in groups}
    for row in rows:
        # Select non-overlapping calendar quarters. ONS appends footnote 4 to 2019 Q1.
        match = re.fullmatch(r"(Jan-Mar|Apr-Jun|Jul-Sep|Oct-Dec) (\d{4})4?", str(row[0]).strip())
        if not match:
            continue
        period = date(int(match[2]), QUARTER_START[match[1]], 1)
        for group, columns in groups.items():
            values = [float(row[column]) for column in columns]
            # The workbook displays thousands but stores the levels as individual counts.
            data[group][period] = dict(zip(A06_MEASURES, [v / 1000 for v in values[:4]] + values[4:]))
    if len(data[ALL_YOUTH]) != 138 or max(data[ALL_YOUTH]) != CURRENT_END:
        raise ValueError("Unexpected quarterly coverage in the A06 release")
    return data


def benchmarks(data):
    return [
        average(data, date(2019, 1, 1), date(2019, 12, 1), 4),
        average(data, date(2022, 1, 1), date(2022, 12, 1), 4),
        average(data, CURRENT_START, CURRENT_END, 4),
        data[CURRENT_END],
    ]


def plot_youth(data):
    fig, axes = plt.subplots(1, 3, figsize=(12, 3.6), layout="constrained", sharex=True)
    chart_start = date(2019, 1, 1)
    students = {period: row for period, row in data[IN_EDUCATION].items() if period >= chart_start}
    others = {period: row for period, row in data[OUT_OF_EDUCATION].items() if period >= chart_start}
    measures = (
        (EMPLOYMENT, "Employment", "% of group"),
        (UNEMPLOYMENT, "Unemployment", "% of labour force"),
        (INACTIVITY, "Economic inactivity", "% of group"),
    )
    for ax, (measure, title, ylabel) in zip(axes, measures):
        line(ax, students, measure, IN_EDUCATION, "#086f69")
        line(ax, others, measure, OUT_OF_EDUCATION, "#a45119")
        ax.set(title=title, ylabel=ylabel, xlim=(chart_start, date(2026, 10, 1)))
        ax.xaxis.set_major_locator(mdates.YearLocator(2, month=7))
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
        ax.grid(axis="y", color="#dee5e9")
        ax.set_axisbelow(True)
        ax.spines[["top", "right"]].set_visible(False)
    fig.legend(*axes[0].get_legend_handles_labels(), loc="outside upper center",
               ncols=2, frameon=False, fontsize=9)
    output = RESULTS / "figures/uk_youth_education.png"
    fig.savefig(output, dpi=160, facecolor="white")
    plt.close(fig)
    return output


def html_rows(rows):
    return "\n".join(
        f'<tr><th scope="row">{escape(label)}</th>'
        + "".join(f"<td>{escape(value)}</td>" for value in values)
        + "</tr>"
        for label, values in rows
    )


def png_data(path):
    return "data:image/png;base64," + base64.b64encode(path.read_bytes()).decode("ascii")


def main():
    report_date = date.today()
    report = ROOT / "reports" / f"{report_date:%Y%m%d}_uk_youth_labour_market_by_education_status.html"
    youth = read_a06()
    build_flows()
    processed = ROOT / "data/processed"
    write_series(processed / "youth_education_quarterly.csv",
                 ({"Quarter start": period, "Education status": group, **row}
                  for group, data in youth.items() for period, row in sorted(data.items())))
    comparisons = {group: benchmarks(data) for group, data in youth.items()}
    labels = ("2019", "2022", "Four quarters to Sep 2026", "Jul–Sep 2026")
    write_series(RESULTS / "tables/uk_youth_education.csv",
                 ({"Education status": group, "Period": label, **values}
                  for group, periods in comparisons.items() for label, values in zip(labels, periods)))

    in_before, _, in_recent, _ = comparisons[IN_EDUCATION]
    out_before, _, out_recent, _ = comparisons[OUT_OF_EDUCATION]
    all_recent = comparisons[ALL_YOUTH][2]
    student_inactivity_share = 100 * in_recent["Inactive (thousands)"] / all_recent["Inactive (thousands)"]

    youth_rows = (
        (f"{group} · {measure.removesuffix(' (%)')}", [f"{p[measure]:.1f}%" for p in periods])
        for group, periods in comparisons.items() for measure in (EMPLOYMENT, UNEMPLOYMENT, INACTIVITY)
    )
    broader = benchmarks(lfs_flows())
    flow_rows = (
        (key, [f"{row[key]:,.0f}" if key == VACANCIES else f"{row[key]:.2f}" for row in broader])
        for key in (VACANCIES, FROM_UNEMPLOYMENT, EXIT, "Inactivity to unemployment (%)", SWITCH)
    )

    template = Template(Path(__file__).with_name("uk_labour_report.html").read_text(encoding="utf-8"))
    page = template.substitute(
        report_date_iso=report_date.isoformat(),
        report_date_label=f"{report_date.day} {report_date:%B %Y}",
        education_unemployment_before=f"{in_before[UNEMPLOYMENT]:.1f}%",
        education_unemployment_recent=f"{in_recent[UNEMPLOYMENT]:.1f}%",
        outside_unemployment_before=f"{out_before[UNEMPLOYMENT]:.1f}%",
        outside_unemployment_recent=f"{out_recent[UNEMPLOYMENT]:.1f}%",
        education_inactivity_share=f"{student_inactivity_share:.0f}%",
        outside_employment_before=f"{out_before[EMPLOYMENT]:.1f}%",
        outside_employment_recent=f"{out_recent[EMPLOYMENT]:.1f}%",
        outside_inactivity_before=f"{out_before[INACTIVITY]:.1f}%",
        outside_inactivity_recent=f"{out_recent[INACTIVITY]:.1f}%",
        youth_figure=png_data(plot_youth(youth)),
        youth_rows=html_rows(youth_rows),
        flows_figure=png_data(RESULTS / "figures/uk_labour_flows.png"),
        flow_rows=html_rows(flow_rows),
    )
    report.parent.mkdir(parents=True, exist_ok=True)
    report.write_text(page, encoding="utf-8")
    print(report)


if __name__ == "__main__":
    main()

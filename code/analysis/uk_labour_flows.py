import csv
import re
from datetime import date
from pathlib import Path
from statistics import fmean

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
from python_calamine import CalamineWorkbook

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data/raw/ons"
RESULTS = ROOT / "results"

QUARTER_START = {"Jan-Mar": 1, "Apr-Jun": 4, "Jul-Sep": 7, "Oct-Dec": 10}
X02_COLUMNS = {
    "ee": "Still in Employment",
    "eu": "Employment to Unemployment",
    "en": "Employment to Economic Inactivity",
    "uu": "Still in Unemployment",
    "ue": "Unemployment to Employment",
    "un": "Unemployment to Economic Inactivity",
    "nn": "Still in Economic Inactivity",
    "ne": "Economic Inactivity to Employment",
    "nu": "Economic Inactivity to Unemployment",
    "switch": "Rates",
}
PAYROLL_ALL = {
    "All-job hire rate (%)": "Job hire rate (%)",
    "All-job separation rate (%)": "Job separation rate (%)",
}
PAYROLL_MAIN = {
    "Main-job entry from outside payroll (%)": "Hires (from non-employment) rate (%)",
    "Main-job exit from payroll (%)": "Separations (into non-employment) rate (%)",
    "Main-job employer switch (%)": "Total job-to-job flow rate, entry (%)",
}
VACANCIES = "Vacancies (thousands)"
FROM_UNEMPLOYMENT = "Unemployment to employment (%)"
FROM_INACTIVITY = "Inactivity to employment (%)"
EXIT = "Employment to unemployment or inactivity (%)"
SWITCH = "LFS job-to-job move (%)"


def vacancy_counts():
    with (RAW / "2026-11-17/ap2y.csv").open(encoding="utf-8-sig", newline="") as source:
        rows = {row[0]: row[1] for row in csv.reader(source) if len(row) == 2}
    if rows.get("CDID") != "AP2Y" or rows.get("Release date") != "17-11-2026":
        raise ValueError("Expected the 17 November 2026 release of AP2Y")
    return {period: float(value) for period, value in rows.items()
            if re.fullmatch(r"\d{4} Q[1-4]", period)}


def lfs_flows():
    vacancies = vacancy_counts()
    with CalamineWorkbook.from_path(RAW / "2026-11-17/x02nov2026.xls") as book:
        rows = book.get_sheet_by_name("Labour market flows SA").to_python()
    header = next(row for row in rows if X02_COLUMNS["eu"] in row)
    columns = {key: header.index(name) for key, name in X02_COLUMNS.items()}
    data = {}
    for row in rows:
        # The workbook stores superscript footnote markers as part of some labels.
        match = re.fullmatch(r"(Jan-Mar|Apr-Jun|Jul-Sep|Oct-Dec) (\d{4})[23]?", str(row[0]).strip())
        if not match:
            continue
        period = date(int(match[2]), QUARTER_START[match[1]], 1)
        quarter = (period.month - 1) // 3 + 1
        values = {key: float(row[column]) for key, column in columns.items()}
        employment = values["ee"] + values["eu"] + values["en"]
        unemployment = values["uu"] + values["ue"] + values["un"]
        inactivity = values["nn"] + values["ne"] + values["nu"]
        data[period] = {
            VACANCIES: vacancies[f"{period.year} Q{quarter}"],
            FROM_UNEMPLOYMENT: 100 * values["ue"] / unemployment,
            FROM_INACTIVITY: 100 * values["ne"] / inactivity,
            "Employment to unemployment (%)": 100 * values["eu"] / employment,
            "Employment to inactivity (%)": 100 * values["en"] / employment,
            "Unemployment to inactivity (%)": 100 * values["un"] / unemployment,
            "Inactivity to unemployment (%)": 100 * values["nu"] / inactivity,
            EXIT: 100 * (values["eu"] + values["en"]) / employment,
            SWITCH: values["switch"],
        }
    return data


def payroll_records(book, sheet, fields, dimensions=()):
    rows = book.get_sheet_by_name(sheet).to_python()
    header = next(row for row in rows if row[0] == "Date")
    columns = {key: header.index(name) for key, name in fields.items()}
    labels = {name: header.index(name) for name in dimensions}
    for row in rows:
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(row[0])):
            record = {key: float(row[column]) for key, column in columns.items()}
            record.update({name: row[column] for name, column in labels.items()})
            yield date.fromisoformat(row[0]), record


def average(data, start, end, expected, exclude=None):
    rows = [row for period, row in data.items()
            if start <= period <= end and period != exclude]
    if len(rows) != expected:
        raise ValueError(f"Expected {expected} observations between {start} and {end}")
    return {key: fmean(row[key] for row in rows) for key in rows[0]}


def write_series(path, rows):
    rows = iter(rows)
    first = next(rows)
    with path.open("w", encoding="utf-8", newline="") as out:
        writer = csv.DictWriter(out, fieldnames=list(first))
        writer.writeheader()
        writer.writerow(first)
        writer.writerows(rows)


def write_summary(lfs, payroll, payroll_by_age):
    lfs_start, lfs_end = date(2025, 10, 1), date(2026, 9, 30)
    payroll_start, payroll_end = date(2025, 3, 1), date(2026, 2, 28)
    columns = [
        ("ONS X02 and AP2Y", lfs, 4, lfs_start, lfs_end),
        ("ONS LEED", payroll, 12, payroll_start, payroll_end),
    ]
    columns.extend((f"ONS LEED · Age {age}", data, 12, payroll_start, payroll_end)
                   for age, data in payroll_by_age.items())
    sensitivity = average(lfs, lfs_start, lfs_end, 3, exclude=date(2026, 4, 1))
    with (RESULTS / "tables/uk_labour_flows.csv").open("w", encoding="utf-8", newline="") as out:
        writer = csv.writer(out)
        writer.writerow(("Source", "Measure", "2019", "2022", "Latest 12 months",
                         "Latest LFS window excluding 2026 Q2"))
        for source, data, count, start, end in columns:
            before = average(data, date(2019, 1, 1), date(2019, 12, 31), count)
            rebound = average(data, date(2022, 1, 1), date(2022, 12, 31), count)
            recent = average(data, start, end, count)
            for key in recent:
                check = sensitivity.get(key) if key != VACANCIES else None
                writer.writerow((source, key, f"{before[key]:.3f}", f"{rebound[key]:.3f}",
                                 f"{recent[key]:.3f}", "" if check is None else f"{check:.3f}"))


def line(ax, data, key, label, color, divisor=1):
    entries = sorted(data.items())
    dates = [period for period, _ in entries]
    values = [row[key] / divisor for _, row in entries]
    ax.plot(dates, values, label=label, color=color, linewidth=1.8)


def plot(lfs, payroll):
    fig, axes = plt.subplots(2, 2, figsize=(11.5, 7.3), layout="constrained", sharex=True)
    teal, purple, ochre = "#007a78", "#59438b", "#a35400"
    vacancies, entries, exits, jobs = axes.flat

    vacancies.set(title="UK vacancies", ylabel="Thousands")
    line(vacancies, lfs, VACANCIES, "Vacancies", teal)
    entries.set(title="LFS · Entries into employment", ylabel="2019 average = 100")
    baseline = average(lfs, date(2019, 1, 1), date(2019, 12, 31), 4)
    entries.axhline(100, color="#bcc5ce", linewidth=1)
    line(entries, lfs, FROM_UNEMPLOYMENT, "From unemployment", teal, baseline[FROM_UNEMPLOYMENT] / 100)
    line(entries, lfs, FROM_INACTIVITY, "From inactivity", purple, baseline[FROM_INACTIVITY] / 100)
    exits.set(title="LFS · Employment exits and job moves", ylabel="Quarterly rate (%)")
    line(exits, lfs, EXIT, "To unemployment or inactivity", purple)
    line(exits, lfs, SWITCH, "Job-to-job moves", teal)
    jobs.set(title="Payroll · Main-job flows", ylabel="Monthly rate (%)")
    for key, label, color in zip(PAYROLL_MAIN, ("Entry from outside payroll", "Exit from payroll",
                                                "Job-to-job moves"), (teal, purple, ochre)):
        line(jobs, payroll, key, label, color)

    for ax in axes.flat:
        ax.set_xlim(date(2015, 1, 1), date(2026, 10, 1))
        ax.xaxis.set_major_locator(mdates.YearLocator(2))
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
        ax.grid(axis="y", color="#e5e9ed", linewidth=0.8)
        ax.set_axisbelow(True)
        ax.spines[["top", "right"]].set_visible(False)
    for ax, location in ((entries, "lower right"), (exits, "upper right"), (jobs, "upper left")):
        ax.legend(loc=location, fontsize=8.5, framealpha=0.92, edgecolor="white")
    fig.suptitle("UK labour-market flows since 2015", fontsize=17, fontweight="bold")
    fig.supxlabel("Sources  ONS Vacancy Survey (AP2Y), Labour Force Survey (X02), and linked payroll data (LEED)",
                  fontsize=9, color="#45515d")
    fig.savefig(RESULTS / "figures/uk_labour_flows.png", dpi=180, facecolor="white")
    plt.close(fig)


def main():
    lfs = lfs_flows()
    with CalamineWorkbook.from_path(RAW / "2026-11-23/labourmarketdynamicsleed.xlsx") as book:
        all_jobs = dict(payroll_records(book, "1a All-jobs - All (SA)", PAYROLL_ALL))
        main_jobs = dict(payroll_records(book, "2a Main-job - All (SA)", PAYROLL_MAIN))
        by_age = {}
        for period, record in payroll_records(book, "2b Main-job - Age (SA)", PAYROLL_MAIN,
                                               dimensions=("Employee age band",)):
            age = record.pop("Employee age band")
            by_age.setdefault(age, {})[period] = record
    if len(lfs) != 100 or max(lfs) != date(2026, 7, 1):
        raise ValueError("Unexpected coverage in the November 2026 X02 release")
    if all_jobs.keys() != main_jobs.keys() or max(all_jobs) != date(2026, 2, 1):
        raise ValueError("Unexpected coverage in the November 2026 LEED release")
    payroll = {period: all_jobs[period] | main_jobs[period] for period in all_jobs}
    if len(by_age) != 5 or any(data.keys() != payroll.keys() for data in by_age.values()):
        raise ValueError("Unexpected coverage in the November 2026 LEED age data")
    processed = ROOT / "data/processed"
    processed.mkdir(parents=True, exist_ok=True)
    (RESULTS / "tables").mkdir(parents=True, exist_ok=True)
    (RESULTS / "figures").mkdir(parents=True, exist_ok=True)
    write_series(processed / "lfs_quarterly.csv",
                 ({"Quarter start": period, **row} for period, row in sorted(lfs.items())))
    write_series(processed / "payroll_monthly.csv",
                 ({"Month": period, **row} for period, row in sorted(payroll.items())))
    write_series(processed / "payroll_by_age_monthly.csv",
                 ({"Month": period, "Age": age, **row} for age, data in by_age.items()
                  for period, row in sorted(data.items())))
    write_summary(lfs, payroll, by_age)
    plot(lfs, payroll)


if __name__ == "__main__":
    main()

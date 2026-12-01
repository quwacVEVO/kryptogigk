import csv
import statistics

INPUT_FILENAME = "results_gr2_z_kolizjami.csv"

UNIT_NAME = "µs"
UNIT_FACTOR = 1e6 

DECIMAL_SEPARATOR = "."

TESTS = [
    ("Naive", "Naive", "Naive Time", "stats_Naive_2_z_kolizjami.csv"),
    ("Fermat", "Fermat", "Fermat Time", "stats_Fermat_2_z_kolizjami.csv"),
    ("Miller-Rabin", "Miller-Rabin", "Miller-Rabin Time", "stats_MillerRabin_2_z_kolizjami.csv"),
]


def LoadResults(filename: str) -> list[dict]:
    with open(filename, "r", newline="", encoding="utf-8") as file:
        return list(csv.DictReader(file, delimiter=";"))


def ComputeStats(times: list[float]) -> dict:
    return {
        "n": len(times),
        "min": min(times),
        "max": max(times),
        "mean": statistics.mean(times),
        "median": statistics.median(times),
    }


def PrintTable(title: str, rows: list[tuple[str, dict]]):
    print(f"\n{title}")
    header = (
        f"{'Grupa':<12}{'Liczba':>8}"
        f"{f'Min [{UNIT_NAME}]':>14}{f'Max [{UNIT_NAME}]':>16}"
        f"{f'Średnia [{UNIT_NAME}]':>16}{f'Mediana [{UNIT_NAME}]':>16}"
    )
    print(header)
    print("-" * len(header))
    for label, s in rows:
        print(
            f"{label:<12}{s['n']:>8}"
            f"{s['min'] * UNIT_FACTOR:>14.6f}{s['max'] * UNIT_FACTOR:>16.6f}"
            f"{s['mean'] * UNIT_FACTOR:>16.6f}{s['median'] * UNIT_FACTOR:>16.6f}"
        )


def FormatValue(x: float) -> str:
    return f"{x * UNIT_FACTOR:.6f}".replace(".", DECIMAL_SEPARATOR)


def SaveTable(filename: str, rows: list[tuple[str, dict]]):
    with open(filename, "w", newline="", encoding="utf-8-sig") as file:
        writer = csv.writer(file, delimiter=";")
        writer.writerow([
            "Grupa",
            "Liczba",
            f"Min [{UNIT_NAME}]",
            f"Max [{UNIT_NAME}]",
            f"Średnia [{UNIT_NAME}]",
            f"Mediana [{UNIT_NAME}]",
        ])
        for label, s in rows:
            writer.writerow([
                label,
                s["n"],
                FormatValue(s["min"]),
                FormatValue(s["max"]),
                FormatValue(s["mean"]),
                FormatValue(s["median"]),
            ])


def Main():
    data = LoadResults(INPUT_FILENAME)
    print(f"Wczytano {len(data)} liczb z pliku {INPUT_FILENAME}")

    for name, result_col, time_col, output_filename in TESTS:
        all_times = [float(r[time_col]) for r in data]
        prime_times = [float(r[time_col]) for r in data if r[result_col] == "True"]
        composite_times = [float(r[time_col]) for r in data if r[result_col] == "False"]

        rows = [("Wszystkie", ComputeStats(all_times))]
        if prime_times:
            rows.append(("Pierwsze", ComputeStats(prime_times)))
        if composite_times:
            rows.append(("Złożone", ComputeStats(composite_times)))

        PrintTable(f"Test: {name}", rows)
        SaveTable(output_filename, rows)
        print(f"Zapisano do pliku {output_filename}")


if __name__ == "__main__":
    Main()
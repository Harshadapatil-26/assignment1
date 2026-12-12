"""Task 2: Fetch student scores from a public mock JSON dataset, compute averages, and plot a bar chart.

Note: The configured endpoint is a publicly hosted mock dataset on GitHub
(not real student examination records).
"""

import math
from pathlib import Path
import matplotlib.pyplot as plt
import requests

API_URL = "https://raw.githubusercontent.com/stivenson/students-api/master/students.json"
CHARTS_DIR = Path(__file__).resolve().parent / "charts"
CHART_PATH = CHARTS_DIR / "student_average_scores.png"
REQUEST_TIMEOUT_SECONDS = 15
MIN_GRADE = 0.0
MAX_GRADE = 5.0


def fetch_students(api_url: str = API_URL) -> list[dict]:
    """Fetch student records from the public mock JSON API."""
    try:
        response = requests.get(api_url, timeout=REQUEST_TIMEOUT_SECONDS)
        response.raise_for_status()
        data = response.json()
    except requests.exceptions.Timeout:
        print(f"Error: Request timed out after {REQUEST_TIMEOUT_SECONDS} seconds.")
        return []
    except ValueError as error:
        print(f"Error: Response was not valid JSON: {error}")
        return []
    except requests.exceptions.RequestException as error:
        print(f"Error: Failed to fetch student data from API: {error}")
        return []

    if not isinstance(data, dict) or not isinstance(data.get("students"), list):
        print("Error: Unexpected JSON structure (missing 'students' list).")
        return []

    return data["students"]


def calculate_student_averages(raw_students: list[dict]) -> list[tuple[str, float]]:
    """Validate student records and compute each student's average grade.

    Validation rules:
    - Each record must be a dictionary.
    - 'name' must be a non-empty string.
    - 'grades' must be a non-empty list.
    - Each grade must be a finite number (int or float, not bool) in [0.0, 5.0].
    - Invalid grade items are skipped; students with zero valid grades are skipped.
    """
    student_averages: list[tuple[str, float]] = []

    for index, record in enumerate(raw_students, start=1):
        if not isinstance(record, dict):
            print(f"Skipping record #{index}: expected an object, got {type(record).__name__}.")
            continue

        raw_name = record.get("name")
        if not isinstance(raw_name, str) or not raw_name.strip():
            print(f"Skipping record #{index}: missing or invalid student name.")
            continue
        name = raw_name.strip()

        raw_grades = record.get("grades")
        if not isinstance(raw_grades, list) or not raw_grades:
            print(f"Skipping '{name}': missing or empty 'grades' list.")
            continue

        valid_grades: list[float] = []
        for grade in raw_grades:
            if (
                isinstance(grade, bool)
                or not isinstance(grade, (int, float))
                or not math.isfinite(grade)
                or not (MIN_GRADE <= grade <= MAX_GRADE)
            ):
                print(f"Warning for '{name}': ignoring invalid grade {grade!r}.")
                continue
            valid_grades.append(float(grade))

        if not valid_grades:
            print(f"Skipping '{name}': no valid numeric grades available.")
            continue

        student_avg = sum(valid_grades) / len(valid_grades)
        student_averages.append((name, student_avg))

    return student_averages


def calculate_overall_average(student_scores: list[tuple[str, float]]) -> float | None:
    """Calculate the overall average score while guarding against division by zero."""
    if not student_scores:
        return None

    total_score = sum(score for _, score in student_scores)
    return total_score / len(student_scores)


def display_summary(
    student_scores: list[tuple[str, float]],
    overall_average: float,
) -> None:
    """Print each student's average score and the overall average."""
    print("\nStudent Average Scores (Public Mock Dataset):")
    print("-" * 42)
    print(f"{'Student Name':<22} | {'Average Score'}")
    print("-" * 42)
    for name, avg_score in student_scores:
        print(f"{name:<22} | {avg_score:.2f}")
    print("-" * 42)
    print(f"Total valid students : {len(student_scores)}")
    print(f"Overall average score: {overall_average:.2f}")


def create_and_save_chart(
    student_scores: list[tuple[str, float]],
    overall_average: float,
    output_path: Path = CHART_PATH,
) -> None:
    """Generate a labeled bar chart of student average scores, save it, and display it."""
    output_path.parent.mkdir(parents=True, exist_ok=True)

    names = [name for name, _ in student_scores]
    scores = [score for _, score in student_scores]

    fig, ax = plt.subplots(figsize=(9, 5))
    bars = ax.bar(names, scores, color="#4C72B0", edgecolor="#2C4875", width=0.55)

    # Show the overall average as a horizontal reference line across the chart.
    ax.axhline(
        overall_average,
        color="#D9534F",
        linestyle="--",
        linewidth=1.8,
        label=f"Overall Average ({overall_average:.2f})",
    )

    ax.bar_label(bars, fmt="%.2f", padding=4)
    ax.set_ylim(0, MAX_GRADE + 0.8)
    ax.set_xlabel("Student Name")
    ax.set_ylabel("Average Score (0–5 Scale)")
    ax.set_title("Student Average Scores (Public Mock Dataset)")
    ax.grid(axis="y", linestyle=":", alpha=0.6)
    ax.legend()

    fig.tight_layout()
    fig.savefig(output_path, dpi=150)
    print(f"\nChart saved to: {output_path}")

    plt.show()
    plt.close(fig)


def main() -> None:
    """Run Task 2: fetch mock student data, calculate averages, save and show bar chart."""
    print("Fetching student data from public mock JSON dataset...")
    raw_students = fetch_students()

    if not raw_students:
        print("No student records available to process. Exiting without creating a chart.")
        return

    print(f"Fetched {len(raw_students)} student record(s).")

    student_scores = calculate_student_averages(raw_students)
    overall_average = calculate_overall_average(student_scores)

    if overall_average is None:
        print("No valid student scores found. Cannot calculate average or generate chart.")
        return

    display_summary(student_scores, overall_average)
    create_and_save_chart(student_scores, overall_average, CHART_PATH)


if __name__ == "__main__":
    main()

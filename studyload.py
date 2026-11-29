"""Build a study plan from a JSON file with daily time budgets."""

import argparse
import json
from datetime import date
from pathlib import Path


def parse_date(value, label):
    if not isinstance(value, str):
        raise ValueError(f"{label}: expected YYYY-MM-DD")
    try:
        parsed = date.fromisoformat(value)
    except ValueError:
        raise ValueError(f"{label}: expected YYYY-MM-DD") from None
    if parsed.isoformat() != value:
        raise ValueError(f"{label}: expected YYYY-MM-DD")
    return parsed


def require_int(value, minimum, label):
    if type(value) is not int or value < minimum:
        raise ValueError(f"{label}: expected an integer >= {minimum}")
    return value


def parse_input(data):
    if not isinstance(data, dict):
        raise ValueError("Expected a JSON object")
    capacity = data.get("capacity")
    assignments = data.get("assignments")
    if not isinstance(capacity, dict) or not capacity:
        raise ValueError("capacity: expected a nonempty date-to-minutes object")
    if not isinstance(assignments, list):
        raise ValueError("assignments: expected a list")

    days = {
        parse_date(day, "capacity"): require_int(minutes, 0, f"capacity[{day}]")
        for day, minutes in capacity.items()
    }
    tasks = []
    identifiers = set()
    for index, task in enumerate(assignments):
        label = f"assignments[{index}]"
        if not isinstance(task, dict):
            raise ValueError(f"{label}: expected an object")

        identifier = task.get("id")
        title = task.get("title")
        for field, value in (("id", identifier), ("title", title)):
            if not isinstance(value, str) or not value.strip() or not value.isprintable():
                raise ValueError(f"{label}.{field}: expected nonempty single-line text")
        if identifier in identifiers:
            raise ValueError(f"{label}.id: duplicate {identifier!r}")
        identifiers.add(identifier)
        tasks.append({
            "id": identifier,
            "title": title,
            "deadline": parse_date(task.get("deadline"), f"{label}.deadline"),
            "minutes": require_int(task.get("minutes"), 1, f"{label}.minutes"),
            "priority": require_int(task.get("priority", 1), 1, f"{label}.priority"),
        })
    return days, tasks


def plan(data):
    days, tasks = parse_input(data)
    ordered = sorted(tasks, key=lambda task: (task["deadline"], -task["priority"], task["id"]))
    remaining = {task["id"]: task["minutes"] for task in ordered}
    schedule = []
    for day, capacity in sorted(days.items()):
        available = capacity
        sessions = []
        for task in ordered:
            if available == 0:
                break
            if day > task["deadline"]:
                continue
            minutes = min(available, remaining[task["id"]])
            if minutes:
                sessions.append({"id": task["id"], "title": task["title"], "minutes": minutes})
                available -= minutes
                remaining[task["id"]] -= minutes
        schedule.append({
            "date": day.isoformat(),
            "capacity": capacity,
            "planned": capacity - available,
            "sessions": sessions,
        })

    risks = [
        {
            "id": task["id"],
            "title": task["title"],
            "deadline": task["deadline"].isoformat(),
            "missing_minutes": remaining[task["id"]],
        }
        for task in ordered
        if remaining[task["id"]]
    ]
    return {
        "schedule": schedule,
        "risks": risks,
        "total_minutes": sum(task["minutes"] for task in ordered),
        "planned_minutes": sum(day["planned"] for day in schedule),
    }


def escape_markdown(value):
    # Escape input punctuation so titles display literally in the report.
    punctuation = "\\*_{}[]<>()#+-.!|&~" + chr(96)
    return "".join("\\" + char if char in punctuation else char for char in value)


def render_report(result):
    lines = [
        "# План учебной нагрузки",
        "",
        f"Распределено **{result['planned_minutes']} из {result['total_minutes']} мин**.",
        f"Заданий с дефицитом времени: **{len(result['risks'])}**.",
        "",
        "## План по дням",
        "",
        "| Дата | Запланировано / доступно | Задания |",
        "| --- | ---: | --- |",
    ]
    for day in result["schedule"]:
        details = ", ".join(
            f"{escape_markdown(session['title'])} ({session['minutes']} мин)"
            for session in day["sessions"]
        )
        lines.append(f"| {day['date']} | {day['planned']} / {day['capacity']} мин | {details or '—'} |")

    lines.extend(["", "## Риск срыва дедлайна", ""])
    if not result["risks"]:
        lines.append("Все задания помещаются в указанный бюджет времени.")
    for risk in result["risks"]:
        title = escape_markdown(risk["title"])
        lines.append(f"- {title} — не хватает **{risk['missing_minutes']} мин** до {risk['deadline']}.")
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, type=Path, help="input JSON file")
    parser.add_argument("--output", required=True, type=Path, help="directory for report.md and plan.json")
    args = parser.parse_args()
    try:
        data = json.loads(args.input.read_text(encoding="utf-8-sig"))
        result = plan(data)
        args.output.mkdir(parents=True, exist_ok=True)
        (args.output / "plan.json").write_text(
            json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n"
        )
        (args.output / "report.md").write_text(render_report(result), encoding="utf-8", newline="\n")
    except (OSError, ValueError) as error:
        parser.exit(2, f"studyload: {error}\n")
    print(f"Planned {result['planned_minutes']}/{result['total_minutes']} min; risks: {len(result['risks'])}")
    print(f"Output: {args.output / 'report.md'}, {args.output / 'plan.json'}")


if __name__ == "__main__":
    main()

import json
from pathlib import Path
from flask import Flask, render_template, request, redirect, url_for

app = Flask(__name__)

BASE_DIR = Path(__file__).parent
TASKS_FILE = BASE_DIR / "json" / "tasks.json"


def load_tasks():
    with open(TASKS_FILE, "r", encoding="utf-8") as file:
        return json.load(file)


def save_tasks(tasks):
    with open(TASKS_FILE, "w", encoding="utf-8") as file:
        json.dump(tasks, file, indent=2)


def get_next_id(tasks):
    if not tasks:
        return 1
    return max(task["id"] for task in tasks) + 1


@app.route("/")
def home():
    tasks = load_tasks()
    return render_template("index.html", tasks=tasks)


@app.route("/add", methods=["POST"])
def add():
    tasks = load_tasks()

    title = request.form.get("title", "").strip()
    date = request.form.get("date", "").strip()

    if title and date:
        new_task = {
            "id": get_next_id(tasks),
            "title": title,
            "done": False,
            "date": date
        }

        tasks.append(new_task)
        save_tasks(tasks)

    return redirect(url_for("home"))


@app.route("/toggle/<int:task_id>", methods=["POST"])
def toggle_task(task_id):
    tasks = load_tasks()

    for task in tasks:
        if task["id"] == task_id:
            task["done"] = not task["done"]
            break

    save_tasks(tasks)
    return redirect(url_for("home"))


@app.route("/delete/<int:task_id>", methods=["POST"])
def delete_task(task_id):
    tasks = load_tasks()

    tasks = [task for task in tasks if task["id"] != task_id]

    save_tasks(tasks)
    return redirect(url_for("home"))


if __name__ == "__main__":
    app.run(debug=True)
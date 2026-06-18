# Import Python's built-in JSON module so we can read and write .json files.
import json

# Import Path so we can build safe file paths relative to this project folder.
from pathlib import Path

# Import Flask tools:
# - Flask creates the web app,
# - render_template sends data into HTML,
# - request reads form data,
# - redirect sends the user back to the home page,
# - url_for builds safe internal URLs.
from flask import Flask, render_template, request, redirect, url_for

# Create the Flask application.
app = Flask(__name__)

# Get the folder where this app.py file lives.
BASE_DIR = Path(__file__).parent

# Point to the tasks JSON file.
TASKS_FILE = BASE_DIR / "json" / "tasks.json"

# Point to the progress JSON file that will store reward progress.
PROGRESS_FILE = BASE_DIR / "json" / "progress.json"


# Make sure the json folder exists.
# parents=True allows Python to create parent folders if needed.
# exist_ok=True prevents an error if the folder already exists.
TASKS_FILE.parent.mkdir(parents=True, exist_ok=True)


# If tasks.json does not exist yet, create it with an empty list.
if not TASKS_FILE.exists():
    TASKS_FILE.write_text("[]", encoding="utf-8")


# If progress.json does not exist yet, create it with default reward progress.
if not PROGRESS_FILE.exists():
    PROGRESS_FILE.write_text(
        json.dumps(
            {
                "claimed_level": 0
            },
            indent=2
        ),
        encoding="utf-8"
    )


# Read and return all tasks from tasks.json.
def load_tasks():
    # Open the tasks file in read mode using UTF-8 text encoding.
    with open(TASKS_FILE, "r", encoding="utf-8") as file:
        # Convert JSON text into a Python list and return it.
        return json.load(file)


# Save the updated task list back into tasks.json.
def save_tasks(tasks):
    # Open the tasks file in write mode using UTF-8 text encoding.
    with open(TASKS_FILE, "w", encoding="utf-8") as file:
        # Convert the Python list into formatted JSON and write it to the file.
        json.dump(tasks, file, indent=2)


# Read and return reward progress from progress.json.
def load_progress():
    # Open the progress file in read mode.
    with open(PROGRESS_FILE, "r", encoding="utf-8") as file:
        # Convert JSON text into a Python dictionary and return it.
        return json.load(file)


# Save reward progress back into progress.json.
def save_progress(progress):
    # Open the progress file in write mode.
    with open(PROGRESS_FILE, "w", encoding="utf-8") as file:
        # Convert the Python dictionary into formatted JSON and write it.
        json.dump(progress, file, indent=2)


# Generate the next unique task ID.
def get_next_id(tasks):
    # If there are no tasks yet, start IDs at 1.
    if not tasks:
        return 1

    # Otherwise, find the biggest existing ID and add 1.
    return max(task["id"] for task in tasks) + 1


# Count how many tasks are marked done.
def get_total_stars(tasks):
    # Count 1 star for every completed task.
    return sum(1 for task in tasks if task.get("done"))


# Convert total stars into the current reachable level.
# Example:
# 0-2 stars = level 0 reached
# 3-5 stars = level 1 reached
# 6-8 stars = level 2 reached
# 9-11 stars = level 3 reached
def get_reached_level(total_stars):
    # Integer division by 3 tells us how many full groups of 3 stars were earned.
    return total_stars // 3


# Home page route.
@app.route("/")
def home():
    # Load tasks from the JSON file.
    tasks = load_tasks()

    # Load saved reward progress from the progress file.
    progress = load_progress()

    # Count all completed tasks for today's star total.
    total_stars = get_total_stars(tasks)

    # Figure out how many 3-star milestones have been reached.
    reached_level = get_reached_level(total_stars)

    # Read the last level the user already claimed.
    claimed_level = progress.get("claimed_level", 0)

    # The next level to unlock is one above the last claimed level.
    next_level = claimed_level + 1

    # Each level requires 3 more total stars.
    next_goal = next_level * 3

    # A chest is ready if the user has reached at least the next level.
    chest_ready = reached_level >= next_level

    # Calculate progress toward the next goal.
    # Clamp the bar to 100 so it doesn't overflow visually.
    progress_percent = min((total_stars / next_goal) * 100, 100) if next_goal > 0 else 0

    # Render the page and pass all values into the template.
    return render_template(
        "index.html",
        tasks=tasks,
        total_stars=total_stars,
        reached_level=reached_level,
        claimed_level=claimed_level,
        next_level=next_level,
        next_goal=next_goal,
        chest_ready=chest_ready,
        progress_percent=progress_percent
    )


# Route that handles adding a new mission.
@app.route("/add", methods=["POST"])
def add():
    # Load the current task list.
    tasks = load_tasks()

    # Read the mission title from the form and remove extra spaces.
    title = request.form.get("title", "").strip()

    # Read the mission date from the form and remove extra spaces.
    date = request.form.get("date", "").strip()

    # Only create a task if both fields were filled in.
    if title and date:
        # Build the new task dictionary.
        new_task = {
            "id": get_next_id(tasks),
            "title": title,
            "done": False,
            "date": date
        }

        # Add the new task to the list.
        tasks.append(new_task)

        # Save the updated task list.
        save_tasks(tasks)

    # Return the user to the home page.
    return redirect(url_for("home"))


# Route that toggles a mission between done and not done.
@app.route("/toggle/<int:task_id>", methods=["POST"])
def toggle_task(task_id):
    # Load the current task list.
    tasks = load_tasks()

    # Loop through each task to find the matching ID.
    for task in tasks:
        # If this is the task the user clicked...
        if task["id"] == task_id:
            # Flip done from True to False or False to True.
            task["done"] = not task["done"]
            # Stop looping once we found the correct task.
            break

    # Save the updated tasks.
    save_tasks(tasks)

    # Return the user to the home page.
    return redirect(url_for("home"))


# Route that removes one mission.
@app.route("/delete/<int:task_id>", methods=["POST"])
def delete_task(task_id):
    # Load the current tasks.
    tasks = load_tasks()

    # Build a new list that keeps every task except the one being deleted.
    tasks = [task for task in tasks if task["id"] != task_id]

    # Save the updated list.
    save_tasks(tasks)

    # Return the user to the home page.
    return redirect(url_for("home"))


# Route that claims the current chest and advances to the next level.
@app.route("/next-level", methods=["POST"])
def next_level():
    # Load current tasks.
    tasks = load_tasks()

    # Load current saved progress.
    progress = load_progress()

    # Count total completed tasks for the day.
    total_stars = get_total_stars(tasks)

    # Figure out how many full 3-star levels are actually reached.
    reached_level = get_reached_level(total_stars)

    # Read the currently claimed level.
    claimed_level = progress.get("claimed_level", 0)

    # Only advance if the player has really earned the next level.
    if reached_level > claimed_level:
        # Save the newly claimed level.
        progress["claimed_level"] = claimed_level + 1

        # Write the updated progress to disk.
        save_progress(progress)

    # Return the user to the home page.
    return redirect(url_for("home"))


# Start the Flask development server when this file is run directly.
if __name__ == "__main__":
    # debug=True reloads the app when code changes and shows useful errors.
    app.run(debug=True)
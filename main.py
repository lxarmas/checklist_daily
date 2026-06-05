import json

with open("json/tasks.json", "r", encoding="utf-8") as file:
    tasks = json.load(file)

print("Daily Checklist:\n")

for i, task in enumerate(tasks, start=1):
    status = "Done" if task["done"] else "Not done"
    print(f"{i}. {task['title']} - {status}")
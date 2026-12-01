from agent import run_agent

TASKS = [
    "Which planet has a longer day, Mars or Jupiter, and by how many hours?",
    "Using their radii, how many times wider is Jupiter than Mars?",
    "How many moons does Neptune have, and what is the name of its smallest moon?",
]

for number, task in enumerate(TASKS, start=1):
    print("Task", number, ":", task)
    result = run_agent(task)
    for step in result["steps"]:
        for call in step.get("tool_calls", []):
            print("  Step", step["step"], "->", call["tool"], call["arguments"])
    print("Final answer:", result["final_answer"])
    print("Stop reason:", result["stop_reason"])
    print("Steps taken:", len(result["steps"]))
    print()
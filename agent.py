import json
import httpx
import ollama
from tools import TOOLS, run_tool

MODEL = "qwen3:4b"
client = ollama.Client(timeout=900)

MAX_STEPS = 6
MAX_TOOL_ERRORS = 2
MAX_TIMEOUTS = 1
MAX_RECENT_MESSAGES = 6

SYSTEM_PROMPT = """You are a NASA solar system assistant.
Use the search_docs tool to find facts. Only use facts from the search results.
Use calculate or convert_units for any math or unit conversion.
In your final answer, list the source URL of every NASA page you used.
If the documents do not contain the answer, say so clearly instead of guessing."""


def trim_context(messages):
    """Keep the system prompt, the task, and only the most recent messages."""
    recent = messages[2:][-MAX_RECENT_MESSAGES:]
    while recent and recent[0]["role"] == "tool":
        recent = recent[1:]
    return messages[:2] + recent


def save_trajectory(trajectory):
    """Add one task's full trajectory to the log file as a line of JSON."""
    with open("trajectory_log.jsonl", "a", encoding="utf-8") as file:
        file.write(json.dumps(trajectory) + "\n")


def run_agent(task):
    """Run the agent loop on one task and return its trajectory."""
    messages = [{"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": task}]
    trajectory = {"task": task, "steps": [], "final_answer": None, "stop_reason": None}
    tool_errors = 0
    timeouts = 0
    step = 0

    while step < MAX_STEPS:
        step += 1
        # OBSERVE: trim the context, then note how much the agent can see right now
        messages = trim_context(messages)
        record = {"step": step, "messages_in_context": len(messages)}

        # DECIDE: ask the model what to do next
        try:
            response = client.chat(model=MODEL, messages=messages, tools=TOOLS, think=True)
        except httpx.TimeoutException:
            timeouts += 1
            record["event"] = "model timed out"
            trajectory["steps"].append(record)
            if timeouts > MAX_TIMEOUTS:
                trajectory["stop_reason"] = "failed: the model timed out too many times"
                break
            continue

        message = response.message
        record["thinking"] = message.thinking
        messages.append(message)

        # FINISH: no tool calls means the model gave its final answer
        if not message.tool_calls:
            record["final_answer"] = message.content
            trajectory["steps"].append(record)
            trajectory["final_answer"] = message.content
            trajectory["stop_reason"] = "success: final answer given"
            break

        # ACT and RECORD: run each tool the model asked for
        record["tool_calls"] = []
        for call in message.tool_calls:
            name = call.function.name
            arguments = dict(call.function.arguments)
            result = run_tool(name, arguments)
            if "error" in result:
                tool_errors += 1
            record["tool_calls"].append({"tool": name, "arguments": arguments, "result": result})
            messages.append({"role": "tool", "tool_name": name, "content": json.dumps(result)})
        trajectory["steps"].append(record)

        if tool_errors > MAX_TOOL_ERRORS:
            trajectory["stop_reason"] = "failed: too many tool errors"
            break

    if trajectory["stop_reason"] is None:
        trajectory["stop_reason"] = "stopped: reached the step limit"
    if trajectory["final_answer"] is None:
        trajectory["final_answer"] = ("I could not complete this task safely. Reason: "
                                      + trajectory["stop_reason"])
    save_trajectory(trajectory)
    return trajectory


if __name__ == "__main__":
    result = run_agent("How many moons does Mars have?")
    print("Final answer:", result["final_answer"])
    print("Stop reason:", result["stop_reason"])
    print("Steps taken:", len(result["steps"]))
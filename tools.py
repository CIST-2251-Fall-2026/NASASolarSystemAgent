from retrieval import load_documents, make_chunks, search

CHUNKS = make_chunks(load_documents())


def search_docs(query):
    """Search the NASA document chunks and return the best matches with their sources."""
    results = []
    for score, chunk in search(query, CHUNKS):
        results.append({"chunk_id": chunk["id"], "title": chunk["title"],
                        "url": chunk["url"], "score": score, "text": chunk["text"]})
    if not results:
        return {"results": [], "note": "No matching passages found in the NASA documents."}
    return {"results": results}


def calculate(a, operation, b):
    """Add, subtract, multiply, or divide two numbers."""
    if operation == "add":
        answer = a + b
    elif operation == "subtract":
        answer = a - b
    elif operation == "multiply":
        answer = a * b
    elif operation == "divide":
        answer = a / b
    return {"a": a, "operation": operation, "b": b, "result": round(answer, 4)}


def convert_units(amount, from_unit, to_unit):
    """Convert miles and kilometers, or Fahrenheit and Celsius."""
    if from_unit == "fahrenheit" and to_unit == "celsius":
        result = (amount - 32) * 5 / 9
    elif from_unit == "celsius" and to_unit == "fahrenheit":
        result = amount * 9 / 5 + 32
    else:
        factors = {("miles", "kilometers"): 1.609344, ("kilometers", "miles"): 0.621371}
        result = amount * factors[(from_unit, to_unit)]
    return {"amount": amount, "from_unit": from_unit, "to_unit": to_unit,
            "result": round(result, 2)}


TOOLS = [
    {"type": "function", "function": {
        "name": "search_docs",
        "description": "Search the NASA solar system documents and return the best matching passages with their source URLs.",
        "parameters": {"type": "object",
            "properties": {
                "query": {"type": "string", "description": "Words to search for, such as Mars moons."}},
            "required": ["query"]}}},
    {"type": "function", "function": {
        "name": "calculate",
        "description": "Add, subtract, multiply, or divide two numbers.",
        "parameters": {"type": "object",
            "properties": {
                "a": {"type": "number", "description": "The first number."},
                "operation": {"type": "string", "enum": ["add", "subtract", "multiply", "divide"],
                              "description": "The math operation to do."},
                "b": {"type": "number", "description": "The second number."}},
            "required": ["a", "operation", "b"]}}},
    {"type": "function", "function": {
        "name": "convert_units",
        "description": "Convert an amount between miles and kilometers, or between fahrenheit and celsius.",
        "parameters": {"type": "object",
            "properties": {
                "amount": {"type": "number", "description": "The amount to convert."},
                "from_unit": {"type": "string", "enum": ["miles", "kilometers", "fahrenheit", "celsius"],
                              "description": "The unit to convert from."},
                "to_unit": {"type": "string", "enum": ["miles", "kilometers", "fahrenheit", "celsius"],
                            "description": "The unit to convert to."}},
            "required": ["amount", "from_unit", "to_unit"]}}},
]

REGISTRY = {"search_docs": search_docs, "calculate": calculate, "convert_units": convert_units}


def validate_call(name, arguments):
    """Check the tool name and arguments before running anything."""
    if name not in REGISTRY:
        raise ValueError("Unknown tool: " + str(name))
    for tool in TOOLS:
        if tool["function"]["name"] == name:
            schema = tool["function"]["parameters"]
    if not isinstance(arguments, dict) or set(arguments) != set(schema["required"]):
        raise ValueError("Missing or extra argument")
    for key, rule in schema["properties"].items():
        value = arguments[key]
        if rule["type"] == "string":
            if not isinstance(value, str) or value.strip() == "":
                raise ValueError(key + " must be non-empty text")
            if "enum" in rule and value not in rule["enum"]:
                raise ValueError(key + " must be one of: " + ", ".join(rule["enum"]))
        elif rule["type"] == "number":
            if type(value) not in (int, float):
                raise ValueError(key + " must be a number")
    return True


def run_tool(name, arguments):
    """Validate a tool request, run it, and return the result or an error message."""
    try:
        validate_call(name, arguments)
        return REGISTRY[name](**arguments)
    except ValueError as error:
        return {"error": "Invalid request: " + str(error)}
    except KeyError:
        return {"error": "Tool failed: that unit conversion is not supported"}
    except (ZeroDivisionError, TypeError) as error:
        return {"error": "Tool failed: " + str(error)}


if __name__ == "__main__":
    print(run_tool("calculate", {"a": 10, "operation": "divide", "b": 2}))
    print(run_tool("calculate", {"a": 10, "operation": "divide", "b": 0}))
    print(run_tool("convert_units", {"amount": 5, "from_unit": "miles", "to_unit": "celsius"}))
    print(run_tool("delete_files", {}))
    print(run_tool("calculate", {"a": "ten", "operation": "add", "b": 2}))
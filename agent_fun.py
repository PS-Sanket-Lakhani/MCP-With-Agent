import asyncio
import json
import re
import sys
from contextlib import AsyncExitStack, suppress
from inspect import isawaitable
from typing import Any, Dict, List

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from ollama import chat  # pip install ollama

SYSTEM = (
    "You are a cheerful weekend helper. You can call MCP tools.\n"
    "Decide step-by-step internally, but do not show your reasoning.\n"
    "If you need a tool, output ONLY JSON like this:\n"
    '{"action":"tool_name","args":{}}\n'
    "If you can answer, output ONLY JSON like this:\n"
    '{"action":"final","answer":"..."}\n'
    "Use only tools that directly help with the user's request. "
    "After a tool returns enough information, answer with final JSON."
)


def extract_json(text: str) -> Dict[str, Any]:
    text = text.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*", "", text)
        text = re.sub(r"\s*```$", "", text)

    try:
        return json.loads(text)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", text, flags=re.DOTALL)
        if not match:
            raise
        return json.loads(match.group(0))


def llm_json(messages: List[Dict[str, str]]) -> Dict[str, Any]:
    resp = chat(model="mistral:7b", messages=messages, options={"temperature": 0.2})
    txt = resp["message"]["content"]
    try:
        return extract_json(txt)
    except Exception:
        # force JSON if model drifted
        fix = chat(model="mistral:7b",
                   messages=[{"role": "system", "content": "Return ONLY valid JSON."},
                             {"role": "user", "content": txt}],
                   options={"temperature": 0})
        return extract_json(fix["message"]["content"])


def describe_tools(tools: List[Any]) -> str:
    lines = ["Available tools:"]
    for tool in tools:
        schema = getattr(tool, "inputSchema", None) or {}
        description = getattr(tool, "description", "") or ""
        lines.append(f"- {tool.name}: {description} args_schema={json.dumps(schema)}")
    return "\n".join(lines)


async def run_with_status(label: str, work: Any) -> Any:
    if not isawaitable(work):
        raise TypeError("run_with_status expects an awaitable")

    if not sys.stdout.isatty():
        print(f"Agent: {label}...", flush=True)
        return await work

    task = asyncio.create_task(work)
    frames = "-\\|/"
    i = 0
    try:
        while not task.done():
            sys.stdout.write(f"\rAgent: {label} {frames[i % len(frames)]}")
            sys.stdout.flush()
            i += 1
            await asyncio.sleep(0.15)
        return await task
    finally:
        sys.stdout.write("\r" + " " * (len(label) + 12) + "\r")
        sys.stdout.flush()
        if not task.done():
            task.cancel()
            with suppress(asyncio.CancelledError):
                await task


async def main():
    server_path = sys.argv[1] if len(sys.argv) > 1 else "server_fun.py"
    exit_stack = AsyncExitStack()
    stdio = await exit_stack.enter_async_context(
        stdio_client(StdioServerParameters(command="python", args=[server_path]))
    )
    r_in, w_out = stdio
    session = await exit_stack.enter_async_context(ClientSession(r_in, w_out))
    await session.initialize()

    tools = (await session.list_tools()).tools
    tool_index = {t.name: t for t in tools}
    print("Connected tools:", list(tool_index.keys()))

    history = [{"role": "system", "content": f"{SYSTEM}\n\n{describe_tools(tools)}"}]
    try:
        while True:
            user = input("You: ").strip()
            if not user or user.lower() in {"exit","quit"}: break
            history.append({"role": "user", "content": user})

            for step in range(1, 5):  # small safety loop
                decision = await run_with_status(
                    f"step {step}/4 thinking", asyncio.to_thread(llm_json, history)
                )
                if decision.get("action") == "final":
                    answer = decision.get("answer","")
                    print("Agent:", answer)
                    history.append({"role":"assistant","content": answer})
                    break

                tname = decision.get("action")
                args = decision.get("args", {})
                if tname not in tool_index:
                    history.append({"role":"assistant","content": f"(unknown tool {tname})"})
                    continue

                result = await run_with_status(
                    f"step {step}/4 calling {tname}", session.call_tool(tname, args)
                )
                payload = result.content[0].text if result.content else result.model_dump_json()
                history.append({"role":"assistant","content": json.dumps(decision)})
                history.append({"role":"user","content": f"Observation from {tname}: {payload}"})
            else:
                print("Agent: I could not finish that request in the tool-call limit.")
    finally:
        await exit_stack.aclose()

if __name__ == "__main__":
    asyncio.run(main())

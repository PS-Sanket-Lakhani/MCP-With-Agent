# MCP Fun Agent

This project is a small terminal-based AI agent that uses a local Ollama model to decide when to call MCP tools. The MCP server exposes a few simple "fun" tools for weather, book recommendations, jokes, dog images, and trivia.

The main entry point is `agent_fun.py`. It starts `server_fun.py` over stdio, discovers the available MCP tools, asks the Ollama model what to do, calls tools when needed, and prints the final answer.

## Project Files

| File | Purpose |
| --- | --- |
| `agent_fun.py` | Terminal client/agent. Connects to the MCP server, sends prompts to Ollama, parses JSON decisions, calls MCP tools, and prints answers. |
| `server_fun.py` | MCP stdio server. Defines the available tools using `FastMCP`. |
| `.venv/` | Optional local Python virtual environment, if you created one. |
| `__pycache__/` | Python cache files generated when scripts run. |

## How It Works

1. You run `python agent_fun.py`.
2. `agent_fun.py` starts `server_fun.py` as an MCP stdio server.
3. The agent asks the server for its available tools.
4. You type a question in the terminal.
5. The local Ollama model, currently `mistral:7b`, returns a JSON decision:
   - call a tool, for example `{"action":"random_joke","args":{}}`
   - or answer directly, for example `{"action":"final","answer":"..."}`
6. If a tool is needed, the agent calls it through MCP.
7. The tool result is added back into the conversation as an observation.
8. The model produces a final JSON answer.
9. The agent prints the answer.

The agent also shows progress messages while slow steps are running, for example:

```text
Agent: step 1/4 thinking...
Agent: step 1/4 calling book_recs...
Agent: step 2/4 thinking...
Agent: Here are two book recommendations...
```

## Requirements

You need:

- Python 3.10 or newer
- Ollama installed and running
- The `mistral:7b` model available in Ollama
- Python packages:
  - `mcp`
  - `ollama`
  - `requests`

This project was tested with:

```text
Python 3.14.0
mcp 1.26.0
ollama 0.6.2
requests 2.32.5
```

## Setup

Open PowerShell in the project folder:

```powershell
cd C:\Users\SanketLakhani\Desktop\Projects\L2
```

Optional: create and activate a virtual environment:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Install dependencies:

```powershell
python -m pip install mcp ollama requests
```

Make sure Ollama is installed and running. Then check your local models:

```powershell
ollama list
```

If `mistral:7b` is missing, download it:

```powershell
ollama pull mistral:7b
```

## Running The Agent

Run:

```powershell
python agent_fun.py
```

You should see:

```text
Connected tools: ['get_weather', 'book_recs', 'random_joke', 'random_dog', 'trivia']
You:
```

Type a question and press Enter.

To exit:

```text
quit
```

or:

```text
exit
```

## Example Prompts

Ask for a joke:

```text
tell me a joke
```

Ask for book recommendations:

```text
recommend 3 books about space
```

Ask for weather using coordinates:

```text
what is the weather at latitude 19.076 and longitude 72.8777
```

Ask for a random dog image:

```text
show me a dog picture
```

Ask for trivia:

```text
give me a trivia question
```

## Available MCP Tools

### `get_weather`

Returns current weather for a latitude and longitude using Open-Meteo.

Arguments:

```json
{
  "latitude": 19.076,
  "longitude": 72.8777
}
```

Example user prompt:

```text
what is the weather at latitude 19.076 and longitude 72.8777
```

### `book_recs`

Returns simple book suggestions for a topic using Open Library.

Arguments:

```json
{
  "topic": "space",
  "limit": 5
}
```

Example user prompt:

```text
recommend 5 books about psychology
```

### `random_joke`

Returns a safe single-line joke using JokeAPI.

Arguments:

```json
{}
```

Example user prompt:

```text
tell me a joke
```

### `random_dog`

Returns a random dog image URL using Dog CEO.

Arguments:

```json
{}
```

Example user prompt:

```text
show me a random dog image
```

### `trivia`

Returns one multiple-choice trivia question using Open Trivia DB.

Arguments:

```json
{}
```

Example user prompt:

```text
give me a trivia question
```

## Running The MCP Server Directly

Normally you do not need to run `server_fun.py` manually. The agent starts it automatically.

For a basic import/runtime check, you can run:

```powershell
python server_fun.py
```

Because this is a stdio MCP server, it expects an MCP client to connect over stdin/stdout. If you run it directly from the terminal, it may appear to wait or exit depending on the environment.

## Code Overview

### `agent_fun.py`

Important parts:

- `SYSTEM`: tells the model to return only JSON decisions.
- `extract_json()`: handles model output that may include Markdown code fences or extra text.
- `llm_json()`: calls Ollama and parses the model response as JSON.
- `describe_tools()`: adds available MCP tools and schemas to the model prompt.
- `run_with_status()`: shows progress messages while slow model/tool steps run.
- `main()`: starts the MCP server, initializes the client session, reads user input, runs the tool loop, and prints answers.

The agent uses a maximum of 4 tool/LLM steps per user message:

```python
for step in range(1, 5):
```

If it cannot finish within that limit, it prints:

```text
Agent: I could not finish that request in the tool-call limit.
```

### `server_fun.py`

Important parts:

- Creates an MCP server:

```python
mcp = FastMCP("FunTools")
```

- Registers tools with:

```python
@mcp.tool()
```

- Starts the stdio server:

```python
mcp.run()
```

## Progress Messages

The agent now shows progress because local model calls and internet API calls can take time.

In an interactive terminal, it displays a small spinner:

```text
Agent: step 1/4 thinking -
Agent: step 1/4 thinking \
Agent: step 1/4 thinking |
Agent: step 1/4 thinking /
```

When running through a pipe or non-interactive terminal, it prints normal lines:

```text
Agent: step 1/4 thinking...
Agent: step 1/4 calling random_joke...
```

This makes it clear that the agent is still working.

## Troubleshooting

### `ModuleNotFoundError: No module named 'ollama'`

Install the Ollama Python package:

```powershell
python -m pip install ollama
```

### `ModuleNotFoundError: No module named 'mcp'`

Install the MCP Python SDK:

```powershell
python -m pip install mcp
```

### `ModuleNotFoundError: No module named 'requests'`

Install Requests:

```powershell
python -m pip install requests
```

### Ollama model is missing

Check available models:

```powershell
ollama list
```

Download `mistral:7b`:

```powershell
ollama pull mistral:7b
```

### Ollama is not running

Start Ollama from the Ollama desktop app or run:

```powershell
ollama serve
```

Then try:

```powershell
python agent_fun.py
```

### The agent takes a long time

This can happen because:

- local model inference is slow
- the MCP tool is calling an external API
- the model uses multiple reasoning/tool steps

The progress messages show what is happening:

```text
Agent: step 1/4 thinking...
Agent: step 1/4 calling get_weather...
Agent: step 2/4 thinking...
```

### The model calls the wrong tool

This can happen with smaller local models. The prompt in `SYSTEM` already tells the model to use only relevant tools and to finalize after a useful tool result.

If it still happens often, try:

- using a stronger Ollama model
- lowering the temperature further
- making the user prompt more specific
- reducing the available tools

### API request fails

The tools call public APIs:

- Open-Meteo
- Open Library
- JokeAPI
- Dog CEO
- Open Trivia DB

If a request fails, check:

- internet connection
- API availability
- firewall/proxy settings

## Verification Commands

Check Python syntax:

```powershell
python -m py_compile agent_fun.py server_fun.py
```

Check installed packages:

```powershell
python -m pip show mcp ollama requests
```

Check Ollama models:

```powershell
ollama list
```

Run a quick non-interactive test:

```powershell
'tell me a joke','quit' | python agent_fun.py
```

Expected behavior:

- the agent connects to MCP tools
- it shows progress messages
- it calls `random_joke`
- it prints a final answer

## Notes

- The server uses stdio transport, so do not print extra logs from `server_fun.py` unless you know how they affect MCP communication.
- User-facing status messages belong in `agent_fun.py`, not `server_fun.py`.
- The agent expects the model to return JSON. `extract_json()` makes this more forgiving, but better prompts and stronger models will improve reliability.
- Public API tools may be slower or temporarily unavailable.

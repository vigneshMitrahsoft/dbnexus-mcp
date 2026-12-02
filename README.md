# dbNexus MCP Server --- Mock Sample

A Python-based [Model Context Protocol
(MCP)](https://modelcontextprotocol.io/) server that exposes sample
dbNexus database diagrams to MCP clients.

This sample is intended for local development and testing with:

-   **MCP Inspector** --- inspect the MCP server, discover tools, and
    invoke them manually.
-   **Claude Desktop** --- connect Claude Desktop to the local MCP
    server and test natural-language requests.

The sample reads diagram data from a JSON file. It does not require a
live dbNexus account or database.

> **Important:** This is a mock/sample integration. The sample data is
> not private customer data, and this version does not implement dbNexus
> production OAuth or call the dbNexus Node.js APIs. Do not expose this
> unauthenticated sample server publicly or use it for production
> customer data.

------------------------------------------------------------------------

## 1. Features

The server exposes two read-only tools:

  -----------------------------------------------------------------------
  Tool                    Description             Parameters
  ----------------------- ----------------------- -----------------------
  `list_diagrams`         Lists available         `search` (optional),
                          diagrams, with optional `page` (optional,
                          search and pagination   default `1`), `limit`
                                                  (optional, default
                                                  `20`)

  `get_diagram`           Returns the details and `diagram_id` (required)
                          DBML for a specific     
                          diagram                 
  -----------------------------------------------------------------------

Example diagram IDs in the sample data:

-   `diag_hrms_001` --- HRMS Database (PostgreSQL)
-   `diag_ecommerce_001` --- E-commerce Database (MySQL)
-   `diag_crm_001` --- CRM Database (SQL Server)

The actual diagram records and DBML are maintained in
`src/data/sample_data.json`. You can add or edit sample diagrams there
without changing the MCP tool implementation, provided you preserve the
expected JSON structure.

------------------------------------------------------------------------

## 2. Project structure

The expected project structure is:

``` text
dbnexus-mcp-mock-sample/
├── src/
│   ├── server.py
│   ├── data_store.py
│   └── data/
│       └── sample_data.json
├── requirements.txt
├── .gitignore
└── README.md
```

Responsibilities:

-   `src/server.py` --- creates the FastMCP server and registers the MCP
    tools.
-   `src/data_store.py` --- loads and searches the JSON sample data.
-   `src/data/sample_data.json` --- contains the mock diagram metadata
    and DBML.
-   `requirements.txt` --- Python dependencies.

If your local filenames differ, adjust the commands below to match your
project.

------------------------------------------------------------------------

## 3. Prerequisites

Install the following:

1.  **Python 3.10 or later** (use a version supported by the MCP SDK
    version in your `requirements.txt`).
2.  **Node.js and npm** --- required for running MCP Inspector and the
    `mcp-remote` bridge through `npx`.
3.  **Claude Desktop** --- required only for Claude Desktop testing.
4.  **Git** --- optional, for source control.

Verify the installations:

``` powershell
python --version
node --version
npm --version
```

On Windows, if `python` is not recognised, try:

``` powershell
py --version
```

------------------------------------------------------------------------

## 4. Install and run locally

### 4.1 Open the project directory

In PowerShell:

``` powershell
cd D:\projects\MCP\dbnexus-mcp-mock-sample
```

Replace the path with the directory where you cloned or extracted the
project.

### 4.2 Create a virtual environment

``` powershell
py -m venv .venv
```

Activate it:

``` powershell
.\.venv\Scripts\Activate
```

If PowerShell blocks script execution for the current session, run:

``` powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate
```

### 4.3 Install dependencies

``` powershell
python -m pip install --upgrade pip
pip install -r requirements.txt
```

The project should include the official Python MCP SDK (`mcp`) and any
other dependencies required by the implementation.

### 4.4 Start the MCP server

From the project root:

``` powershell
python -m src.server
```

If `src` is not configured as a Python package in your project, use:

``` powershell
python .\src\server.py
```

The server should start on:

``` text
http://localhost:8080/mcp
```

Keep this terminal running while testing with MCP Inspector or Claude
Desktop.

> The `/mcp` route is an MCP protocol endpoint, not a normal web page.
> Opening it in a browser using a plain GET request may return an error
> such as `Not Acceptable` or indicate that the client must accept
> `text/event-stream`. That alone does not mean the MCP server is
> broken. Use an MCP client such as MCP Inspector to test it.

------------------------------------------------------------------------

## 5. Test using MCP Inspector

MCP Inspector provides a UI for connecting to the server, listing tools,
inspecting their schemas, and invoking them.

### 5.1 Start the MCP server

In PowerShell terminal 1:

``` powershell
cd D:\projects\MCP\dbnexus-mcp-mock-sample
.\.venv\Scripts\Activate
python -m src.server
```

Keep it running.

### 5.2 Launch MCP Inspector

Open a second PowerShell terminal. You do not need to stop the server.

``` powershell
npx -y @modelcontextprotocol/inspector
```

The Inspector command will display a local browser URL, usually similar
to:

``` text
http://localhost:6274
```

Open the URL printed by the command. If a different port is shown, use
that URL.

### 5.3 Configure the connection

In MCP Inspector, configure the connection as follows:

  Setting     Value
  ----------- -----------------------------
  Transport   Streamable HTTP
  URL         `http://localhost:8080/mcp`

Click **Connect**.

After connecting, open the **Tools** section. You should see:

-   `list_diagrams`
-   `get_diagram`

If the tools do not appear, check the server terminal for startup or
import errors, confirm that the URL and transport are correct, and
ensure that the server is still running.

### 5.4 Test `list_diagrams`

Select `list_diagrams` and use these example inputs:

**List all diagrams**

``` json
{
  "search": "",
  "page": 1,
  "limit": 20
}
```

**Search for HRMS**

``` json
{
  "search": "HRMS",
  "page": 1,
  "limit": 20
}
```

**Search for CRM**

``` json
{
  "search": "CRM",
  "page": 1,
  "limit": 10
}
```

Run the tool. The response should contain matching diagram metadata and
identifiers.

### 5.5 Test `get_diagram`

Select `get_diagram` and provide:

``` json
{
  "diagram_id": "diag_hrms_001"
}
```

Run the tool. The response should include the HRMS diagram details and
its DBML.

Try the other sample IDs:

``` json
{
  "diagram_id": "diag_ecommerce_001"
}
```

``` json
{
  "diagram_id": "diag_crm_001"
}
```

Also test an unknown ID to confirm that the tool returns a clear
not-found response.

------------------------------------------------------------------------

## 6. Connect to Claude Desktop

Claude Desktop can connect to a local MCP server through its local MCP
server configuration. For this sample, use `mcp-remote` to bridge Claude
Desktop's local STDIO configuration to the server's Streamable HTTP
endpoint.

### 6.1 Start the MCP server first

In a PowerShell terminal:

``` powershell
cd D:\projects\MCP\dbnexus-mcp-mock-sample
.\.venv\Scripts\Activate
python -m src.server
```

Leave the server running.

### 6.2 Locate the Claude Desktop configuration file

The easiest way to find the correct configuration file is:

1.  Open Claude Desktop.
2.  Open **Settings**.
3.  Go to **Developer**.
4.  Select **Edit Config**.

Claude Desktop opens its active `claude_desktop_config.json` file.

The path can vary by installation. On some Windows installations, it is
under a path similar to:

``` text
C:\Users\<YOUR_WINDOWS_USER>\AppData\Local\Claude-Data\<installation-id>\claude_desktop_config.json
```

Use the file opened by Claude Desktop rather than assuming that a
particular `%APPDATA%` path is correct.

### 6.3 Add the dbNexus MCP server configuration

Add the following entry to `claude_desktop_config.json`:

``` json
{
  "mcpServers": {
    "dbnexus": {
      "command": "npx",
      "args": [
        "-y",
        "mcp-remote",
        "http://localhost:8080/mcp",
        "--allow-http"
      ]
    }
  }
}
```

If the file already contains other MCP servers, preserve them and add
`dbnexus` inside the existing `mcpServers` object. Do not replace the
other server entries.

For example, with an existing server:

``` json
{
  "mcpServers": {
    "existing-server": {
      "command": "some-command",
      "args": []
    },
    "dbnexus": {
      "command": "npx",
      "args": [
        "-y",
        "mcp-remote",
        "http://localhost:8080/mcp",
        "--allow-http"
      ]
    }
  }
}
```

`--allow-http` is for local development over HTTP. Do not use it for a
deployed HTTPS endpoint unless the bridge's current documentation
specifically requires it.

### 6.4 Restart Claude Desktop

1.  Save `claude_desktop_config.json`.
2.  Fully quit Claude Desktop.
3.  Start Claude Desktop again.
4.  Open **Settings → Developer** and check that the `dbnexus` MCP
    server is listed and running.
5.  Open a new chat and check the available tools.

Claude Desktop may prompt to start or allow the server. Approve the
local connection.

### 6.5 Test with natural-language prompts

Try these prompts in Claude:

**List all diagrams**

``` text
Show me all available database diagrams from dbNexus.
```

**Find the HRMS diagram**

``` text
Find the HRMS database diagram and show its diagram ID and database type.
```

**Retrieve DBML**

``` text
Retrieve the complete DBML for the HRMS database diagram.
```

**Explain relationships**

``` text
Explain the relationships between employees, departments and designations in the HRMS database diagram.
```

**Find the CRM diagram**

``` text
Find the CRM database diagram and retrieve its DBML.
```

Claude should invoke `list_diagrams` and/or `get_diagram` as
appropriate. You can inspect the tool invocation details in Claude's MCP
interface.

------------------------------------------------------------------------

## 7. Connect Claude Desktop to a deployed Railway server

After deploying the MCP server to Railway and assigning a public HTTPS
domain, you can connect Claude Desktop to the remote server through
`mcp-remote`.

Example remote URL:

``` text
https://mcp.dbnexus.io/mcp
```

Use this configuration:

``` json
{
  "mcpServers": {
    "dbnexus": {
      "command": "npx",
      "args": [
        "-y",
        "mcp-remote",
        "https://mcp.dbnexus.io/mcp"
      ]
    }
  }
}
```

Replace the example URL with your actual Railway domain or configured
custom domain.

For a production dbNexus service, implement OAuth and require user
authentication. Do not expose mock customer data or private diagrams
through an unauthenticated endpoint.

------------------------------------------------------------------------

## 8. Troubleshooting

### Issue: MCP endpoint returns `Not Acceptable` in a browser

**Why it happens:** `/mcp` is an MCP protocol endpoint. A normal browser
GET request does not behave like a compatible MCP client request.

**What to do:** Test through MCP Inspector using Streamable HTTP, or
through Claude Desktop.

### Issue: Tools are not visible in MCP Inspector

Check the following:

1.  Confirm the Python server is running.
2.  Confirm the Inspector transport is **Streamable HTTP**.
3.  Confirm the URL is `http://localhost:8080/mcp`.
4.  Check the Python terminal for import errors or exceptions.
5.  Confirm that the tools are registered with the MCP server.
6.  Disconnect and reconnect in Inspector after fixing the server.

### Issue: Response contains `<coroutine object ...>`

This usually means an asynchronous function was called without being
awaited, or the MCP tool and imported function use the same name and
cause a naming collision.

For synchronous JSON-backed sample data, use a normal `def` in the data
layer and alias the import:

``` python
from data_store import list_diagrams as fetch_diagrams

@mcp.tool()
async def list_diagrams(
    search: str = "",
    page: int = 1,
    limit: int = 20
) -> dict:
    return fetch_diagrams(
        search=search,
        page=page,
        limit=limit
    )
```

If the data-layer function is asynchronous, await it:

``` python
return await fetch_diagrams(...)
```

Do not return an un-awaited coroutine from an MCP tool.

### Issue: Claude Desktop does not show the dbNexus server

1.  Verify that you edited the configuration file opened by **Settings →
    Developer → Edit Config**.
2.  Validate that the JSON syntax is correct. JSON does not allow
    trailing commas or comments.
3.  Confirm that Node.js and `npx` work in a normal terminal.
4.  Confirm that the Python MCP server is running.
5.  Fully quit and restart Claude Desktop.
6.  Review the Claude Desktop MCP logs for the underlying startup error.

### Issue: `npx` or `mcp-remote` fails

Check:

``` powershell
node --version
npm --version
npx --version
```

Then test the package directly:

``` powershell
npx -y mcp-remote --help
```

If your environment uses a proxy, firewall, or restricted npm registry,
verify that it allows the package to be downloaded and executed.

### Issue: Claude connects but tool calls fail

Check the Python server terminal for errors. Verify the JSON data file
exists at the path expected by `data_store.py`, and confirm that the
diagram IDs in the request exist in `sample_data.json`.

------------------------------------------------------------------------

## 9. Adding more sample diagrams

Add another diagram object to:

``` text
src/data/sample_data.json
```

Use a unique `diagram_id` and follow the same field structure as the
existing records.

For example, the record should contain the diagram identifier, display
name, database type, and DBML content, using the exact property names
expected by `data_store.py`.

After editing the JSON file:

1.  Save the file.
2.  Restart the Python MCP server if it loads the JSON only once at
    startup.
3.  Reconnect in MCP Inspector if necessary.
4.  Call `list_diagrams` and then `get_diagram` with the new ID.

------------------------------------------------------------------------

## 10. Production architecture and security notes

The mock server is a local testing implementation. The intended
production dbNexus architecture is:

``` text
ChatGPT / Claude / other MCP clients
                 |
                 | MCP over Streamable HTTP
                 | OAuth access token
                 v
       Python dbNexus MCP server
                 |
                 | Authorization: Bearer <user_access_token>
                 v
         Node.js dbNexus APIs
                 |
                 | Validate identity and permissions
                 | Enforce tenant and diagram ownership
                 v
            dbNexus database
```

Recommended responsibilities:

  -----------------------------------------------------------------------
  Component                           Responsibility
  ----------------------------------- -----------------------------------
  MCP client                          Connects the user's account and
                                      invokes tools

  Python MCP server                   Implements MCP transport and tool
                                      definitions

  Node.js backend                     Owns user authentication, OAuth,
                                      tenant isolation, subscription
                                      checks and authorization

  dbNexus database                    Stores users, diagrams, schemas and
                                      related data
  -----------------------------------------------------------------------

Production requirements:

-   Use HTTPS for the public MCP endpoint.
-   Implement OAuth authorization suitable for MCP clients, including
    PKCE and correct redirect URI validation.
-   Publish the MCP protected-resource metadata endpoint and the
    authorization server's OAuth/OIDC discovery metadata.
-   Use per-user access tokens; do not use one shared service token for
    all customers.
-   Validate tokens and enforce authorization on every Node.js API
    request.
-   Enforce tenant isolation and diagram ownership in the Node.js
    backend.
-   Request only the scopes needed by each tool. Initial read-only
    scopes could include `diagram:list` and `diagram:read`.
-   Keep client secrets, signing keys and other credentials out of
    source control.
-   Apply rate limits, audit logging and sensible request/response size
    limits.
-   Do not expose stack traces, database credentials or internal secrets
    in MCP tool responses.
-   Review tool annotations and permissions before publishing the
    connector in any directory.

The same remote MCP server can support multiple MCP clients, provided it
implements the protocol and authentication requirements expected by each
client.

------------------------------------------------------------------------

## 11. Useful references

-   [Model Context Protocol
    documentation](https://modelcontextprotocol.io/)
-   [MCP Inspector](https://github.com/modelcontextprotocol/inspector)
-   [MCP Python SDK](https://github.com/modelcontextprotocol/python-sdk)
-   [MCP Remote server and authorization
    concepts](https://modelcontextprotocol.io/specification/latest/basic/authorization)
-   [Claude Desktop](https://claude.ai/download)
-   [Claude remote MCP
    connectors](https://support.claude.com/en/articles/11175166-get-started-with-custom-connectors-using-remote-mcp)

------------------------------------------------------------------------

## 12. Quick test checklist

Use this checklist when validating a local setup:

-   [ ] Python and Node.js are installed.
-   [ ] Python virtual environment is created and activated.
-   [ ] Dependencies are installed.
-   [ ] `sample_data.json` exists in `src/data/`.
-   [ ] Python MCP server starts without errors.
-   [ ] MCP Inspector connects using Streamable HTTP.
-   [ ] `list_diagrams` appears in the tool list.
-   [ ] `get_diagram` appears in the tool list.
-   [ ] `list_diagrams` returns the sample diagrams.
-   [ ] `get_diagram` returns the HRMS DBML.
-   [ ] Claude Desktop configuration points to
    `http://localhost:8080/mcp`.
-   [ ] Claude Desktop restarts and shows the dbNexus server.
-   [ ] Claude can list diagrams and retrieve DBML.

**Local MCP endpoint:** `http://localhost:8080/mcp`

**Example remote MCP endpoint:** `https://mcp.dbnexus.io/mcp`

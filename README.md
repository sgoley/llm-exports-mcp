# LLM Exports MCP Server 🤖

A FastMCP server for processing and analyzing LLM conversation exports. This server provides tools to extract, search, summarize, and convert conversations from exported zip files.

## Features

- **Multi-format support**: Handles different conversation export formats (ChatGPT, Claude, etc.)
- **Flexible identification**: Find conversations by ID, UUID, or title/name
- **Batch processing**: Processes all zip files in a directory automatically
- **Rich search capabilities**: Search by keywords with context snippets
- **Multiple output formats**: Generate markdown reports and summaries
- **Command-line flexibility**: Configurable data directory paths

## Installation

Choose between local installation or Docker deployment:

### Option 1: Local Installation

#### Prerequisites
- Python 3.12 or higher
- FastMCP library

#### Setup

1. **Clone the repository**:
   ```bash
   git clone <repository-url>
   cd llm-exports-mcp
   ```

2. **Install dependencies**:
   ```bash
   pip install fastmcp
   # or using uv
   uv add fastmcp
   ```

3. **Create data directory**:
   ```bash
   mkdir data
   ```

4. **Place your exported zip files** in the `data` directory

### Option 2: Docker Installation

#### Prerequisites
- Docker
- Your LLM export zip files

#### Quick Start

1. **Build the image**:
   ```bash
   git clone <repository-url>
   cd llm-exports-mcp
   docker build -t llm-exports-mcp .
   ```

2. **Run with your data directory**:
   ```bash
   # Using default mount point
   docker run --rm -v "$(pwd)/data:/app/data:ro" llm-exports-mcp
   
   # Using environment variable for custom path
   docker run --rm -e DATA_DIR=/mnt/exports -v "/path/to/your/exports:/mnt/exports:ro" llm-exports-mcp
   ```

#### Docker Usage Examples

**Basic usage with local data directory:**
```bash
mkdir data  # Create local data directory
# Copy your zip files to ./data/
docker run --rm -v "$(pwd)/data:/app/data:ro" llm-exports-mcp
```

**Custom data directory with environment variable:**
```bash
# Mount Downloads folder to custom path
docker run --rm \
  -e DATA_DIR=/mnt/downloads \
  -v "$HOME/Downloads:/mnt/downloads:ro" \
  llm-exports-mcp

# Mount external drive
docker run --rm \
  -e DATA_DIR=/mnt/external \
  -v "/Volumes/ExternalDrive/exports:/mnt/external:ro" \
  llm-exports-mcp
```

**Interactive mode for testing:**
```bash
docker run --rm -it -v "$(pwd)/data:/app/data:ro" llm-exports-mcp bash
```

#### Docker Security Features

- ✅ **Non-root user**: Container runs as unprivileged user
- ✅ **Read-only volumes**: Data directory mounted as read-only
- ✅ **Minimal image**: Based on Python slim image
- ✅ **No network exposure**: No ports exposed by default
- ✅ **Isolated environment**: Processes run in container isolation

## Getting Your LLM Export Data

### ChatGPT Exports

1. Go to [ChatGPT Settings](https://chatgpt.com/settings)
2. Navigate to **Data Controls** → **Export Data**

![ChatGPT Export Location](img/Screenshot%202025-09-07%20at%206.54.36%20AM.png)

3. Click **Export** and wait for the download link
4. Download and place the zip file(s) in your `data` directory

![ChatGPT Export Download](img/Screenshot%202025-09-07%20at%206.54.46%20AM.png)

### Claude Exports

1. Go to Claude Settings → Export Data
2. Download the exported zip file
3. Place in your `data` directory

## Usage

### Local Usage

#### Running the Server

```bash
# Default data directory (./data)
python server.py

# Custom data directory
python server.py --data-dir ~/Downloads/llm-exports
python server.py -d /path/to/your/exports

# Expandable paths supported
python server.py -d ~/llm-exports
```

#### Using with MCP Inspector

```bash
npx -y @modelcontextprotocol/inspector .venv/bin/python server.py
```

### Docker Usage

#### Basic Docker Usage

```bash
# Build the image
docker build -t llm-exports-mcp .

# Run with local data directory
docker run --rm -v "$(pwd)/data:/app/data:ro" llm-exports-mcp

# Run in background (detached)
docker run -d --name llm-exports -v "$(pwd)/data:/app/data:ro" llm-exports-mcp

# View logs
docker logs -f llm-exports

# Stop container
docker stop llm-exports && docker rm llm-exports
```

#### Using Environment Variables

```bash
# Custom data directory path
docker run --rm \
  -e DATA_DIR=/mnt/exports \
  -v "/path/to/your/exports:/mnt/exports:ro" \
  llm-exports-mcp

# Multiple environment variables
docker run --rm \
  -e DATA_DIR=/data \
  -e PYTHONUNBUFFERED=1 \
  -v "$(pwd)/data:/data:ro" \
  llm-exports-mcp
```

#### Volume Mounting Options

**Secure read-only mounting (recommended)**:
```bash
# Read-only access to prevent accidental modification
docker run --rm -v "$(pwd)/data:/app/data:ro" llm-exports-mcp
```

**Flexible mounting with environment variables**:
```bash
# From Downloads folder
docker run --rm \
  -e DATA_DIR=/downloads \
  -v "$HOME/Downloads:/downloads:ro" \
  llm-exports-mcp

# From external drive
docker run --rm \
  -e DATA_DIR=/external \
  -v "/Volumes/ExternalDrive/exports:/external:ro" \
  llm-exports-mcp

# From network storage
docker run --rm \
  -e DATA_DIR=/nas \
  -v "/mnt/nas/ai-conversations:/nas:ro" \
  llm-exports-mcp
```

#### Docker with MCP Inspector

```bash
# Install MCP Inspector and run interactively
docker run --rm -it \
  -v "$(pwd)/data:/app/data:ro" \
  -p 3000:3000 \
  llm-exports-mcp \
  bash -c "
    pip install @modelcontextprotocol/inspector && \
    npx @modelcontextprotocol/inspector python server.py --data-dir /app/data
  "
```

## Available Tools

### 1. `list_available_conversations`
Lists all conversations from all zip files in the data directory.

**Output**: 
- Conversation titles/names
- IDs/UUIDs  
- Creation dates
- Source zip files

### 2. `search_conversations`
Search for conversations containing specific keywords or phrases.

**Parameters**:
- `query` (string): Keyword or phrase to search for

**Features**:
- Case-insensitive search
- Searches both titles and content
- Supports multi-word phrases (e.g., "research on project xyz")

### 3. `convert_conversation_to_markdown`
Convert a single conversation to markdown format.

**Parameters**:
- `zip_filename` (string): Name of the source zip file
- `identifier` (string): Conversation ID/UUID or title/name

**Usage Examples**:
```
# By ID
convert_conversation_to_markdown("export.zip", "550e8400-e29b-41d4-a716-446655440000")

# By title
convert_conversation_to_markdown("export.zip", "Python Debugging Help")
```

### 4. `summarize_conversation`
Generate a summary of a conversation with metadata and statistics.

**Parameters**:
- `zip_filename` (string): Name of the source zip file  
- `identifier` (string): Conversation ID/UUID or title/name

**Output includes**:
- Title and ID
- Creation date
- Message count and role distribution
- Content statistics

### 5. `search_and_summarize_conversations`
**🆕 Combination tool** that searches and summarizes matching conversations in one step.

**Parameters**:
- `query` (string): Keyword or phrase to search for
- `max_results` (int, optional): Maximum conversations to summarize (default: 5)

**Output includes**:
- Search results with context snippets
- Full summaries for each match
- Where matches were found (title/content)
- Message statistics and role distribution

### 6. `debug_zip_processing`
Debug tool to inspect zip file processing and troubleshoot issues.

**Output**:
- Directory information
- Zip file discovery results
- File contents validation
- Error reporting

## Supported Export Formats

The server automatically handles different conversation export formats:

### Format 1: ChatGPT-style
```json
{
  "title": "Conversation Title",
  "id": "conversation-uuid",
  "create_time": 1234567890,
  "mapping": { ... }
}
```

### Format 2: Alternative format  
```json
{
  "name": "Conversation Name",
  "uuid": "conversation-uuid", 
  "create_time": 1234567890,
  "mapping": { ... }
}
```

The server uses intelligent field mapping to handle both formats seamlessly.

## Directory Structure

```
llm-exports-mcp/
├── server.py              # Main MCP server
├── Dockerfile             # Docker container definition
├── .dockerignore          # Docker build exclusions
├── README.md              # This documentation
├── pyproject.toml         # Project configuration
├── data/                  # Default data directory
│   ├── export-1.zip       # Your conversation exports
│   ├── export-2.zip
│   └── ...
└── img/                   # Documentation screenshots
    ├── Screenshot...png
    └── ...
```

## Configuration

### Data Directory Options

- **Default**: `./data` (relative to server.py)
- **Custom path**: Use `--data-dir` or `-d` flag
- **Expandable paths**: Supports `~` for home directory
- **Absolute paths**: `/full/path/to/exports`
- **Relative paths**: `../exports`, `./my-data`

### Example Configurations

```bash
# Home directory
python server.py -d ~/llm-exports

# Downloads folder
python server.py -d ~/Downloads

# Absolute path
python server.py -d /Users/username/Documents/ai-conversations

# Relative path
python server.py -d ../conversation-archives
```

## Troubleshooting

### Common Issues

1. **"No zip files found"**
   - Verify zip files are in the correct directory
   - Use `debug_zip_processing` tool to inspect directory contents
   - **Docker**: Check if volume is mounted correctly

2. **"Conversation not found"** 
   - Check conversation ID/title spelling
   - Use `list_available_conversations` to see available options
   - Try searching by partial title match

3. **"Directory does not exist"**
   - Ensure the data directory path is correct
   - Create the directory if it doesn't exist
   - Check file permissions
   - **Docker**: Verify volume mount paths

### Docker-Specific Issues

4. **Container exits immediately**
   - Check if data directory exists: `mkdir data`
   - Verify volume mount syntax: `-v "$(pwd)/data:/app/data:ro"`
   - Check Docker logs: `docker logs <container-name>`

5. **Environment variable not working**
   - Verify DATA_DIR is set: `-e DATA_DIR=/your/path`
   - Ensure mount path matches: `-v "/local/path:/your/path:ro"`
   - Check environment inside container: `docker run -it ... bash -c 'echo $DATA_DIR'`

6. **Permission denied errors**
   - Ensure local data directory is readable
   - Check file ownership: `ls -la data/`
   - Try without `:ro` (read-only) flag temporarily

7. **Volume mount not working**
   - Use absolute paths: `-v "/full/path/to/data:/app/data:ro"`
   - Check path exists: `ls -la /path/to/your/data`
   - Verify Docker has access to mount path

### Debug Commands

**Local debugging:**
```bash
# Check what files are being processed
# Use debug_zip_processing tool via MCP inspector

# Verify server startup
python server.py -d /path/to/data
# Should show: "LLM Exports MCP Server starting with data directory: /path/to/data"
```

**Docker debugging:**
```bash
# Build image
docker build -t llm-exports-mcp .

# Check container logs (if running detached)
docker logs <container-name>

# Interactive debugging
docker run --rm -it -v "$(pwd)/data:/app/data:ro" llm-exports-mcp bash

# Test volume mount
docker run --rm -v "$(pwd)/data:/app/data:ro" llm-exports-mcp ls -la /app/data

# Test environment variables
docker run --rm -e DATA_DIR=/test -v "$(pwd)/data:/test:ro" llm-exports-mcp \
  bash -c 'echo "DATA_DIR=$DATA_DIR" && ls -la $DATA_DIR'

# Check Docker image
docker images | grep llm-exports-mcp

# Rebuild without cache
docker build --no-cache -t llm-exports-mcp .

# Run with verbose output
docker run --rm -e PYTHONUNBUFFERED=1 -v "$(pwd)/data:/app/data:ro" llm-exports-mcp
```

## Development

### Adding New Export Formats

To support additional conversation export formats:

1. Update `get_conversation_title()` and `get_conversation_id()` helper functions
2. Modify conversation parsing logic in `find_conversation()`
3. Test with sample exports from the new format

### Extending Functionality

The server architecture makes it easy to add new tools:

```python
@mcp.tool
def your_new_tool(param: str) -> str:
    """Tool description
    
    Args:
        param: Parameter description
    """
    # Your implementation
    return result
```

## License

MIT License - see LICENSE file for details.

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable  
5. Submit a pull request

---

**Note**: This server processes conversation data locally and does not send any data to external services. All processing happens on your machine for privacy and security.
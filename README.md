# sandbox-launch

CLI tool to create and manage [Docker Desktop Sandboxes](https://docs.docker.com/desktop/features/sandbox/) for [Claude Code](https://claude.ai/code). Run Claude with `--dangerously-skip-permissions` safely inside an isolated microVM.

## Requirements

- Docker Desktop 4.58+
- Python 3.10+

## Installation

```bash
# With uv (recommended)
uv tool install sandbox-launch

# With pip
pip install sandbox-launch
```

Or run directly without installing:

```bash
uvx sandbox-launch create
```

## Usage

### Create a sandbox

```bash
# In your project directory
sandbox-launch create

# With options
sandbox-launch create --project-dir ~/my-project --name my-project-cc
sandbox-launch create --oauth-token sk-ant-oat01-... --yes
sandbox-launch create --extra-domains api.example.com cdn.example.com
```

### Monitor network traffic

```bash
sandbox-launch monitor my-project-cc
```

### Other commands

```bash
# Check Docker environment
sandbox-launch detect

# Build/update template image
sandbox-launch build
```

## What it does

1. **Detects** your Docker environment and project setup
2. **Builds** a template image with Claude Code, Git, GitHub CLI, Node.js, Python, Go, and more
3. **Creates** a Docker Desktop Sandbox (microVM with own kernel)
4. **Configures** the sandbox with your project directory, credentials, and shell customisations
5. **Applies** deny-by-default network policy with package-manager-specific allowlists
6. **Auto-starts** Claude Code on first shell entry (when OAuth token is provided)

### Sandbox features

- Bidirectional file sync at the same absolute path
- Credentials proxied via Docker Desktop (never stored in the VM)
- `yolo` alias for `claude --dangerously-skip-permissions`
- Terminal title shows `🔒 <sandbox-name>` to distinguish from host
- Starship prompt (if configured on host)
- Private Docker daemon inside the sandbox

## Development

```bash
# Clone and install dev dependencies
git clone https://github.com/mrgeoffrich/sandbox-launch-cli
cd sandbox-launch-cli
uv sync --extra dev

# Run tests
uv run pytest -v

# Run from source
uv run sandbox-launch create
```

## License

MIT

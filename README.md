# P0NYIRC - Fast Terminal IRC Client

A lightweight, fast terminal-based IRC client built with Python and blessed.

## Features

- **Fast & Responsive** - Uses blessed library for smooth terminal UI
- **Multi-channel** - Join and manage multiple IRC channels
- **Real-time messaging** - Instant message display
- **User list** - See who's in each channel
- **Channel topics** - Display and view channel topics
- **Full keyboard support** - All common editing shortcuts
- **Default server**: GeekShed (irc.geekshed.net)

## Requirements

- Python 3.8+
- blessed library
- windows-curses (Windows only)

## Installation

```bash
pip install -r requirements.txt
```

## Running

**Windows:**
```bash
run.bat
```

**Linux/macOS:**
```bash
python p0nyirc.py
```

## Usage

### Main Menu
- **C** - Connect to server
- **S** - Server list (pre-configured)
- **Q** - Quit

### Connection Dialog
- **Tab/Enter** - Next field
- **Backspace** - Delete character
- **Esc** - Cancel

### Chat Interface
- **Enter** - Send message
- **Esc** - Disconnect and return to menu

### IRC Commands
- `/join #channel` - Join a channel
- `/part #channel` - Leave a channel
- `/nick newnick` - Change nickname
- `/msg #channel text` - Send private message
- `/me text` - Send action
- `/quit` - Disconnect and quit

### Text Editing
- **Backspace** - Delete character
- **Delete** - Forward delete
- **Left/Right arrows** - Move cursor
- **Home/End** - Jump to start/end of line

### Scrolling
- **Up/Down arrows** - Line by line
- **Page Up/Down** - Page scrolling

## Pre-configured Servers

1. **GeekShed** (irc.geekshed.net:6667) - Default
2. **Libera.Chat** (irc.libera.chat:6667)
3. **OFTC** (irc.oftc.net:6667)

## License

MIT License

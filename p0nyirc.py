#!/usr/bin/env python3
import socket
import threading
import queue
import sys
from datetime import datetime
from collections import defaultdict
from blessed import Terminal

class IRCClient:
    def __init__(self):
        self.server = None
        self.port = 6667
        self.nickname = "p0nyuser"
        self.sock = None
        self.connected = False
        self.message_queue = queue.Queue()
        self.running = False

    def connect(self, server, port, nickname):
        self.close()
        try:
            self.server = server
            self.port = port
            self.nickname = nickname
            self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.sock.settimeout(5)
            self.sock.connect((server, port))
            self.sock.settimeout(None)
            self.connected = True
            self.running = True
            send_cmd = "NICK %s\r\nUSER %s 0 * :%s\r\n" % (nickname, nickname, nickname)
            self.sock.sendall(send_cmd.encode())
            threading.Thread(target=self._read_loop, daemon=True).start()
            return True
        except:
            return False

    def _read_loop(self):
        buffer = ""
        while self.running and self.connected:
            try:
                data = self.sock.recv(4096).decode('utf-8', errors='ignore')
                if not data:
                    break
                buffer += data
                while '\r\n' in buffer:
                    line, buffer = buffer.split('\r\n', 1)
                    self.message_queue.put(line)
            except:
                break

    def send(self, msg):
        if self.connected and self.sock:
            try:
                self.sock.sendall((msg + '\r\n').encode())
            except:
                pass

    def privmsg(self, target, message):
        self.send("PRIVMSG %s :%s" % (target, message))

    def join(self, channel):
        self.send("JOIN %s" % channel)

    def part(self, channel):
        self.send("PART %s" % channel)

    def nick(self, new_nick):
        self.send("NICK %s" % new_nick)

    def quit(self, reason="Leaving"):
        self.send("QUIT :%s" % reason)
        self.close()

    def close(self):
        self.running = False
        self.connected = False
        try:
            self.sock.close()
        except:
            pass

def get_size(term):
    size = term.size
    return (size[0], size[1]) if len(size) >= 2 else (24, 80)

class P0NYIRC:
    def __init__(self):
        self.term = Terminal()
        self.irc = IRCClient()
        self.channels = defaultdict(lambda: {'messages': [], 'users': set(), 'topic': ''})
        self.current_channel = None
        self.input_buffer = ""
        self.running = True
        self.status = "Disconnected"

    def run(self):
        with self.term.fullscreen(), self.term.hidden_cursor():
            while self.running:
                self.process_messages()
                key = self.term.inkey(timeout=0.05)
                self.handle_key(key)
                self.draw()

    def draw(self):
        height, width = get_size(self.term)
        print(self.term.clear + self.term.move(0, 0))
        
        header = " P0NYIRC | %s | %s " % (self.irc.server or 'Disconnected', self.irc.nickname)
        print(self.term.move(0, 0) + self.term.green(header.center(width)))
        
        status_color = self.term.green if self.irc.connected else self.term.yellow
        print(self.term.move(1, 0) + status_color(" Status: %s " % self.status))
        
        if self.irc.connected:
            if self.current_channel and self.current_channel.startswith('#'):
                self.draw_channel(width, height)
            else:
                self.draw_welcome(width)
        else:
            self.draw_help(width)
        
        input_text = "> %s" % self.input_buffer
        print(self.term.move(height - 2, 0) + self.term.green(input_text[:width-1]))
        
        help_text = " /connect | /join #channel | /nick new | /me text | /quit "
        print(self.term.move(height - 1, 0) + help_text[:width-1])

    def draw_channel(self, width, height):
        ch = self.channels[self.current_channel]
        
        user_list = sorted(list(ch['users']))
        info = " %s | Users: %s " % (self.current_channel, len(user_list))
        print(self.term.move(3, 0) + self.term.cyan(info))
        
        if ch['topic']:
            print(self.term.move(4, 0) + self.term.yellow(" Topic: %s" % ch['topic'][:width-20]))
        
        messages = ch['messages']
        visible = height - 8
        start = max(0, len(messages) - visible + 2)
        
        for i, msg in enumerate(messages[start:]):
            y = 6 + i
            if y >= height - 4:
                break
            print(self.term.move(y, 0) + msg[:width-1])

    def draw_welcome(self, width):
        y = 5
        print(self.term.move(y, 0) + self.term.yellow(" Welcome to P0NYIRC! "))
        print(self.term.move(y+1, 0) + self.term.cyan(" Commands:"))
        print(self.term.move(y+2, 0) + "   /connect         - Connect to default server")
        print(self.term.move(y+3, 0) + "   /join #channel   - Join a channel")
        print(self.term.move(y+4, 0) + "   /nick newname    - Change nickname")
        print(self.term.move(y+5, 0) + "   /me text         - Send action")
        print(self.term.move(y+6, 0) + "   /quit            - Disconnect")

    def draw_help(self, width):
        y = 5
        print(self.term.move(y, 0) + self.term.yellow(" P0NYIRC - Fast Terminal IRC Client "))
        print(self.term.move(y+1, 0) + self.term.cyan(" Commands:"))
        print(self.term.move(y+2, 0) + "   /connect         - Connect to default server")
        print(self.term.move(y+3, 0) + "   /join #channel   - Join a channel")
        print(self.term.move(y+4, 0) + "   /nick newname    - Change nickname")
        print(self.term.move(y+5, 0) + "   /me text         - Send action")
        print(self.term.move(y+6, 0) + "   /quit            - Disconnect")

    def handle_key(self, key):
        if not key:
            return
        
        if key.code == 512:
            self.input_buffer = self.input_buffer[:-1]
        elif key.code in (10, 13):
            self.submit_input()
        elif key == '\n' or key == '\r':
            self.submit_input()
        else:
            ch = str(key)
            if ch and len(ch) == 1:
                self.input_buffer += ch

    def submit_input(self):
        cmd = self.input_buffer.strip()
        self.input_buffer = ""
        
        if not cmd:
            return
        
        if cmd.startswith('/'):
            parts = cmd[1:].split(' ', 1)
            command = parts[0].lower()
            args = parts[1] if len(parts) > 1 else ""
            
            if command == "connect":
                if args:
                    if ':' in args:
                        server, port = args.split(':', 1)
                        port = int(port)
                    else:
                        server = args
                        port = 6667
                    if self.irc.connect(server, port, self.irc.nickname):
                        self.status = "Connected!"
                        self.channels.clear()
                        self.current_channel = None
                    else:
                        self.status = "Connection failed!"
                else:
                    if self.irc.connect("irc.geekshed.net", 6667, self.irc.nickname):
                        self.status = "Connected!"
                        self.channels.clear()
                        self.current_channel = None
                    else:
                        self.status = "Connection failed!"
                        
            elif command == "join" and args:
                if self.irc.connected:
                    channel = args.split()[0]
                    if not channel.startswith('#'):
                        channel = '#' + channel
                    if channel not in self.channels:
                        self.channels[channel] = {'messages': [], 'users': set(), 'topic': ''}
                    self.current_channel = channel
                    self.irc.join(channel)
                    
            elif command == "nick" and args:
                new_nick = args.split()[0]
                self.irc.nick(new_nick)
                self.irc.nickname = new_nick
                    
            elif command == "me" and args and self.current_channel:
                self.irc.send("PRIVMSG %s :\x01ACTION %s\x01" % (self.current_channel, args))
                self.add_own_message(self.current_channel, "* %s %s" % (self.irc.nickname, args))
                
            elif command == "quit":
                self.irc.quit()
                self.status = "Disconnected"
                self.channels.clear()
                self.current_channel = None
                
            else:
                if self.irc.connected and self.current_channel:
                    self.irc.privmsg(self.current_channel, cmd)
                    self.add_own_message(self.current_channel, "<%s> %s" % (self.irc.nickname, cmd))
        elif self.irc.connected and self.current_channel:
            self.irc.privmsg(self.current_channel, cmd)
            self.add_own_message(self.current_channel, "<%s> %s" % (self.irc.nickname, cmd))

    def add_own_message(self, channel, message):
        """Add a message we sent so we can see it"""
        if channel not in self.channels:
            self.channels[channel] = {'messages': [], 'users': set(), 'topic': ''}
        self.channels[channel]['messages'].append(message)
        if len(self.channels[channel]['messages']) > 100:
            self.channels[channel]['messages'].pop(0)

    def add_message(self, channel, message):
        if channel not in self.channels:
            self.channels[channel] = {'messages': [], 'users': set(), 'topic': ''}
        timestamp = datetime.now().strftime("%H:%M")
        self.channels[channel]['messages'].append("[%s] %s" % (timestamp, message))
        if len(self.channels[channel]['messages']) > 100:
            self.channels[channel]['messages'].pop(0)

    def process_messages(self):
        while True:
            try:
                line = self.irc.message_queue.get_nowait()
                self.handle_irc_message(line)
            except queue.Empty:
                break

    def handle_irc_message(self, line):
        source = command = None
        params = []
        
        rest = line
        if rest.startswith(':'):
            rest = rest[1:]
            if ' ' in rest:
                source, rest = rest.split(' ', 1)
            else:
                source = rest
                rest = ''
        
        parts = rest.split(' ', 1)
        command = parts[0]
        rest = parts[1] if len(parts) > 1 else ''
        
        if rest.startswith(':'):
            params = [rest[1:]]
        elif ' :' in rest:
            idx = rest.find(' :')
            params = [rest[:idx], rest[idx+2:]]
        else:
            params = rest.split() if rest else []
        
        if command == "PING":
            self.irc.send("PONG %s" % (params[0] if params else ''))
        elif command == "001":
            self.status = "Connected"
            self.add_message("*", "Welcome to the network!")
        elif command == "332":
            if len(params) >= 2:
                channel = params[0].split()[-1] if params[0] else ""
                topic = params[1] if len(params) > 1 else ""
                if channel in self.channels:
                    self.channels[channel]['topic'] = topic
        elif command == "353":
            # 353 response: 353 <nick> <type> <channel> :<user list>
            if len(params) >= 3:
                names_str = params[2]
                channel = params[1] if params[1] else ""
                # Parse names - they may have prefixes like @, +, &
                names = names_str.split()
                if channel in self.channels:
                    for name in names:
                        clean_name = name.strip('@+&~%')
                        if clean_name:
                            self.channels[channel]['users'].add(clean_name)
        elif command == "366":
            if len(params) >= 2:
                channel = params[0]
                if channel.startswith('#') and channel in self.channels:
                    self.current_channel = channel
        elif command == "JOIN":
            if source and params:
                nick = source.split('!')[0]
                channel = params[0]
                if channel not in self.channels:
                    self.channels[channel] = {'messages': [], 'users': set(), 'topic': ''}
                self.channels[channel]['users'].add(nick)
                if nick == self.irc.nickname:
                    self.current_channel = channel
        elif command == "PART":
            if source and params:
                nick = source.split('!')[0]
                channel = params[0]
                if channel in self.channels:
                    self.channels[channel]['users'].discard(nick)
        elif command == "QUIT":
            if source:
                nick = source.split('!')[0]
                for ch in self.channels.values():
                    ch['users'].discard(nick)
        elif command == "NICK":
            if source and params:
                old_nick = source.split('!')[0]
                new_nick = params[0]
                if old_nick == self.irc.nickname:
                    self.irc.nickname = new_nick
                for ch in self.channels.values():
                    if old_nick in ch['users']:
                        ch['users'].remove(old_nick)
                        ch['users'].add(new_nick)
        elif command == "PRIVMSG":
            if source and len(params) >= 2:
                target = params[0]
                msg = params[1]
                nick = source.split('!')[0]
                
                # Handle ACTION messages
                if msg.startswith('\x01ACTION ') and msg.endswith('\x01'):
                    msg = "* %s %s" % (nick, msg[8:-1])
                
                if target not in self.channels:
                    self.channels[target] = {'messages': [], 'users': set(), 'topic': ''}
                timestamp = datetime.now().strftime("%H:%M")
                self.channels[target]['messages'].append("[%s] %s: %s" % (timestamp, nick, msg))
                if len(self.channels[target]['messages']) > 100:
                    self.channels[target]['messages'].pop(0)

def main():
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except:
        pass
    app = P0NYIRC()
    app.run()

if __name__ == "__main__":
    main()

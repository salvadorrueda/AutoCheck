#!/usr/bin/env python3

import curses
import time
import os
import subprocess
import threading
from datetime import datetime

def get_alumnes_content(file_path):
    if not os.path.exists(file_path):
        return []
    try:
        with open(file_path, 'r') as f:
            lines = [line.strip() for line in f.readlines() if line.strip()]
            return lines
    except Exception as e:
        return [f"Error reading file: {e}"]

def check_ping(hostname):
    """Returns True if hostname responds to ping, False otherwise."""
    try:
        response = subprocess.run(
            ["ping", "-c", "1", "-W", "1", hostname],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL
        )
        return response.returncode == 0
    except Exception:
        return False

# Global variables for the background thread
ping_status = {}
content = []

def update_data(file_path):
    global content, ping_status
    while True:
        try:
            new_content = get_alumnes_content(file_path)
            content = new_content
            # Update pings for each student
            for line in new_content:
                parts = [p.strip() for p in line.split(',')]
                if len(parts) >= 3:
                    hostname = parts[2]
                    ping_status[hostname] = check_ping(hostname)
        except Exception:
            pass
        time.sleep(5) # Refresh every 5 seconds

def safe_addstr(stdscr, y, x, text, attr=0, max_width=None):
    """Safely draw string on curses window."""
    try:
        h, w = stdscr.getmaxyx()
        if y >= h or y < 0 or x >= w or x < 0:
            return
        if max_width:
            text = text[:max_width]
        text = text[:w-x-1] # Prevent writing to very last column
        if text:
            stdscr.addstr(y, x, text, attr)
    except curses.error:
        pass

def save_snapshot(content, ping_status):
    """Saves the current data to a timestamped file."""
    now = datetime.now()
    filename = now.strftime("top_alumnes_%H_%M_%d_%m_%Y.txt")
    try:
        with open(filename, 'w') as f:
            f.write(f"Alumnes Top Snapshot - {now.strftime('%H:%M:%S %d/%m/%Y')}\n")
            f.write("-" * 80 + "\n")
            f.write(f"{'NAME':<20} {'EMAIL':<25} {'HOSTNAME':<20} {'STATUS':<10}\n")
            f.write("-" * 80 + "\n")
            for line in content:
                parts = [p.strip() for p in line.split(',')]
                name = parts[0] if len(parts) > 0 else "N/A"
                email = parts[1] if len(parts) > 1 else "N/A"
                hostname = parts[2] if len(parts) > 2 else "N/A"
                is_up = ping_status.get(hostname, False)
                status_text = "UP" if is_up else "DOWN"
                f.write(f"{name:<20} {email:<25} {hostname:<20} {status_text:<10}\n")
        return filename
    except Exception as e:
        return f"Error: {e}"

def main(stdscr):
    # Initial setup
    curses.curs_set(0) # Hide cursor
    stdscr.nodelay(True) # Non-blocking input
    stdscr.timeout(500) # Check for key every 500ms
    
    # Initialize colors
    curses.use_default_colors()
    curses.init_pair(1, curses.COLOR_GREEN, -1) # UP
    curses.init_pair(2, curses.COLOR_RED, -1)   # DOWN
    curses.init_pair(3, curses.COLOR_YELLOW, -1) # Status message
    
    file_path = "alumnes.txt"
    refresh_interval = 5 # seconds
    
    # Start background thread to fetch data and ping
    t = threading.Thread(target=update_data, args=(file_path,), daemon=True)
    t.start()
    
    status_msg = ""
    status_timer = 0
    
    while True:
        stdscr.erase() # Reduce flicker
        height, width = stdscr.getmaxyx()
        
        now = datetime.now().strftime("%H:%M:%S")
        num_students = len(content)
        
        header = f" Alumnes Top - {now} | Students: {num_students} | 's': Save | 'q': Quit"
        safe_addstr(stdscr, 0, 0, header.ljust(width), curses.A_REVERSE, max_width=width)
        
        table_header = f"{'NAME':<20} {'EMAIL':<25} {'HOSTNAME':<20} {'STATUS':<10}"
        if height > 2:
            safe_addstr(stdscr, 2, 0, table_header, curses.A_BOLD, max_width=width)
        
        for i, line in enumerate(content):
            if i + 3 >= height:
                break
            
            parts = [p.strip() for p in line.split(',')]
            name = parts[0] if len(parts) > 0 else "N/A"
            email = parts[1] if len(parts) > 1 else "N/A"
            hostname = parts[2] if len(parts) > 2 else "N/A"
            
            is_up = ping_status.get(hostname, False)
            status_text = "UP" if is_up else "DOWN"
            status_color = curses.color_pair(1) if is_up else curses.color_pair(2)
            
            row_info = f"{name:<20} {email:<25} {hostname:<20}"
            safe_addstr(stdscr, i + 3, 0, row_info, max_width=width)
            if width > 68:
                safe_addstr(stdscr, i + 3, 68, status_text, status_color)
        
        # Display temporary status message
        if status_msg and time.time() < status_timer:
            safe_addstr(stdscr, height-1, 0, status_msg, curses.color_pair(3), max_width=width)
            
        stdscr.refresh()
        
        try:
            key = stdscr.getch()
            if key == ord('q'):
                break
            elif key == ord('s'):
                fname = save_snapshot(content, ping_status)
                status_msg = f"Saved to {fname}"
                status_timer = time.time() + 3 # Show for 3 seconds
        except KeyboardInterrupt:
            break

if __name__ == "__main__":
    curses.wrapper(main)

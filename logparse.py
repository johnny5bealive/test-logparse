#!/usr/bin/env python3

import argparse
import json
import re
import sys
from datetime import datetime


def parse_log_line(line):
    """Parses a log line and returns a dictionary with timestamp, level, and message."""
    pattern = r'(\d{4}-\d{2}-\d{2}(?: \d{2}:\d{2}:\d{2})?)\s+\[(\w+)\]\s+(.*)'
    match = re.match(pattern, line)
    if not match:
        return None

    timestamp_str, level, message = match.groups()
    try:
        if len(timestamp_str) == 10:  # YYYY-MM-DD
            timestamp = datetime.strptime(timestamp_str, '%Y-%m-%d')
        else:  # YYYY-MM-DD HH:MM:SS
            timestamp = datetime.strptime(timestamp_str, '%Y-%m-%d %H:%M:%S')
    except ValueError:
        return None

    return {
        'timestamp': timestamp,
        'level': level,
        'message': message
    }


def level_to_int(level):
    """Converts a level string to an integer for comparison."""
    levels = {
        'DEBUG': 0,
        'INFO': 1,
        'WARN': 2,
        'ERROR': 3,
        'FATAL': 4
    }
    return levels.get(level, -1)


def filter_entries(entries, min_level=None, after=None, before=None):
    """Filters entries based on level and timestamp."""
    filtered = []
    min_level_int = level_to_int(min_level) if min_level else -1

    for entry in entries:
        # Level filter
        if min_level and level_to_int(entry['level']) < min_level_int:
            continue

        # After filter
        if after and entry['timestamp'] <= after:
            continue

        # Before filter
        if before and entry['timestamp'] >= before:
            continue

        filtered.append(entry)

    return filtered


def count_levels(entries):
    """Counts occurrences of each level."""
    counts = {}
    for entry in entries:
        level = entry['level']
        counts[level] = counts.get(level, 0) + 1
    return counts


def read_log_file(file_path):
    """Reads a log file and returns a list of parsed entries."""
    entries = []
    try:
        with open(file_path, 'r') as f:
            for line_num, line in enumerate(f, 1):
                line = line.strip()
                if not line:
                    continue
                parsed = parse_log_line(line)
                if parsed:
                    entries.append(parsed)
                else:
                    print(f"Warning: Malformed line {line_num} skipped", file=sys.stderr)
    except FileNotFoundError:
        print(f"Error: File '{file_path}' not found.", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"Error reading file: {e}", file=sys.stderr)
        sys.exit(1)
    return entries


def parse_datetime_arg(dt_str):
    """Parses a datetime argument string."""
    try:
        if len(dt_str) == 10:  # Date only
            return datetime.strptime(dt_str, '%Y-%m-%d')
        else:  # Full datetime
            return datetime.strptime(dt_str, '%Y-%m-%d %H:%M:%S')
    except ValueError:
        raise argparse.ArgumentTypeError(f"Invalid datetime format: {dt_str}")


def main():
    parser = argparse.ArgumentParser(description='Parse and filter log files.')
    parser.add_argument('file', help='Path to the log file')
    parser.add_argument('--level', choices=['DEBUG', 'INFO', 'WARN', 'ERROR', 'FATAL'],
                        help='Filter by minimum log level')
    parser.add_argument('--after', type=parse_datetime_arg,
                        help='Filter entries after this timestamp (YYYY-MM-DD or YYYY-MM-DD HH:MM:SS)')
    parser.add_argument('--before', type=parse_datetime_arg,
                        help='Filter entries before this timestamp')
    parser.add_argument('--count', action='store_true',
                        help='Print count of entries per level instead of entries')
    parser.add_argument('--json', action='store_true',
                        help='Output matching entries as JSON array')
    parser.add_argument('--pattern', type=str,
                        help='Filter log messages by regex pattern')

    args = parser.parse_args()

    # Read and parse the log file
    entries = read_log_file(args.file)

    # Apply filters
    filtered_entries = filter_entries(entries, args.level, args.after, args.before)

    # Apply regex pattern filter
    if args.pattern:
        try:
            regex = re.compile(args.pattern)
        except re.error as e:
            print(f'Error: Invalid regex pattern: {e}', file=sys.stderr)
            sys.exit(2)
        filtered_entries = [e for e in filtered_entries if regex.search(e['message'])]

    # Handle --count option
    if args.count:
        counts = count_levels(filtered_entries)
        for level in ['DEBUG', 'INFO', 'WARN', 'ERROR', 'FATAL']:
            print(f"{level}: {counts.get(level, 0)}")
        return

    # Output entries
    if args.json:
        # Convert datetime objects to strings for JSON serialization
        json_entries = []
        for entry in filtered_entries:
            json_entry = entry.copy()
            json_entry['timestamp'] = entry['timestamp'].strftime('%Y-%m-%d %H:%M:%S')
            json_entries.append(json_entry)
        print(json.dumps(json_entries, indent=2))
    else:
        for entry in filtered_entries:
            timestamp_str = entry['timestamp'].strftime('%Y-%m-%d %H:%M:%S')
            print(f"{timestamp_str} [{entry['level']}] {entry['message']}")


if __name__ == '__main__':
    try:
        main()
    except argparse.ArgumentTypeError as e:
        print(f"Argument error: {e}", file=sys.stderr)
        sys.exit(2)
    except SystemExit:
        raise
    except Exception as e:
        print(f"Unexpected error: {e}", file=sys.stderr)
        sys.exit(1)
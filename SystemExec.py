#!/usr/bin/env python3
import constants as c
import subprocess
import l_print as lp
import env_settings as e
import sys

class SystemExec():
    def __init__(self):
       self.line_command_cache = {}

    def dump(self):
        print("# exec dump")
        print(self.line_command_cache)

    def base(self, args, tty = False):
        try:
            if tty:
                dev_tty = open("/dev/tty", "r")
                result = subprocess.run(args, stdin=dev_tty)
            else:
                result = subprocess.run(args, capture_output=True, text=True, check=True)
        except subprocess.CalledProcessError as exc:
           lp.l_print_e(c.P_ERROR, f"executing: {exc.cmd}")
           if len(exc.stdout):
               print(f"{exc.stdout}", flush=True, end="")
           if len(exc.stderr):
               lp.l_print_e(c.P_ERROR, f":stderr:{exc.stderr}")
           if not e.P_IGNORE_ERRORS:
               sys.exit(exc.returncode)
           else:
               lp.l_print_e(c.P_ERROR, f":stderr: exit code {exc.returncode}, ignoring error")
           return False # once it was return []
        return result

    def print_args(self, args):
        """wraps command execution, output goes to stdout"""
        cmd = " ".join(args)
        if e.P_DEBUG:
            lp.l_print_e(c.P_EXEC, f"{cmd}")
        #print(self.line_command_cache)
        if not e.P_DISABLE_CACHE and cmd in self.line_command_cache:
            command_output = self.line_command_cache[cmd]
            if e.P_DEBUG:
                lp.l_print_e(c.P_DEBUG, f"cache hit on : {cmd}")
        else:
            result = self.base(args)
            if not result:
                return
            command_output = result.stdout
            if not e.P_DISABLE_CACHE:
                if cmd not in self.line_command_cache:
                    self.line_command_cache[cmd] = command_output
        lines = command_output.split("\n")
        for idx, value in enumerate(lines):
            if idx == len(lines) - 1:
                print(value, end="")
            else:
                print(value)

    def print_cmd(self, cmd):
        """wraps command execution, output goes to stdout"""
        if e.P_DEBUG:
            lp.l_print_e(c.P_EXEC, f"{cmd}")
        exec_args = ["/bin/bash", "-c", cmd]
        print(self.line_command_cache)
        if not e.P_DISABLE_CACHE and cmd in self.line_command_cache:
            command_output = self.line_command_cache[cmd]
            if e.P_DEBUG:
                lp.l_print_e(c.P_DEBUG, f"cache hit on : {cmd}")
        else:
            result = self.base(exec_args)
            if not result:
                return
            command_output = result.stdout
            if not e.P_DISABLE_CACHE:
                if cmd not in self.line_command_cache:
                    self.line_command_cache[cmd] = command_output
        lines = command_output.split("\n")
        for idx, value in enumerate(lines):
            if idx == len(lines) - 1:
                print(value, end="")
            else:
                print(value)

    def owned(cmd):
        """post filter on specific column and regexp"""
        """returns list of lines"""
        if e.P_DEBUG:
            lp.l_print_e(c.P_EXEC, f"{cmd} | owned")
        exec_args = ["/bin/bash", "-c", cmd]
        if not e.P_DISABLE_CACHE and cmd in self.line_command_cache:
            command_output = self.line_command_cache[cmd]
            if e.P_DEBUG:
                lp.l_print_e(c.P_DEBUG, f"cache hit on : {cmd}")
        else:
            result = self.base(exec_args)
            if not result:
                return []
            command_output = result.stdout
            if not e.P_DISABLE_CACHE:
                if cmd not in self.line_command_cache:
                    self.line_command_cache[cmd] = command_output
        return command_output.split("\n")

    def kctl_exec(self,cmd):
        """wraps command execution, passing /dev/tty as input for kctl exec"""
        if e.P_DEBUG:
            lp.l_print_e(c.P_EXEC, f"{cmd}")
        exec_args = ["/bin/bash", "-c", cmd]
        result = self.base(exec_args, tty=True)

    def post_filter(self, cmd, column_name, regex):
        """post filter on specific column and regexp"""
        if e.P_DEBUG:
            lp.l_print_e(c.P_EXEC, f"{cmd} |filter {column_name} on {regex}")
        exec_args = ["/bin/bash", "-c", cmd]
        if not e.P_DISABLE_CACHE and cmd in self.line_command_cache:
            command_output = self.line_command_cache[cmd]
            if e.P_DEBUG:
                lp.l_print_e(c.P_DEBUG, f"cache hit on : {cmd}")
        else:
            result = self.base(exec_args)
            if not result:
                return []
            command_output = result.stdout
            if not e.P_DISABLE_CACHE:
                if cmd not in self.line_command_cache:
                    self.line_command_cache[cmd] = command_output
        lines = command_output.split("\n")
        line_num = 0
        p_in = set_pipe_input()
        header_line = ""
        position = []
        columns = []
        for idx, value in enumerate(lines):
            line = value + "\n"
            if line.startswith(f"#{PLUGIN_NAME}:"):
                p_in = detect_in_plugin_content(p_in, line)
                if detect_output() == "pipe":
                    print(line, end="")
                line_num = 0
                continue
            if line_num == 0 and line.isupper():
                line_num += 1
                position, columns = read_header_line(line)
                header_line = line  # print no heders if there are no matches
                continue
            content = read_row_from_line(position, columns, line)
            line_num += 1
            if column_name in content:
                match = False
                for item in regex:
                    if re.match(item, content[column_name]):
                        match = True
                if match:
                    if header_line:
                        print(header_line, end="")
                        header_line = ""
                    if idx == len(lines) - 1:
                        print(line, end="")
                    else:
                        print(line, end="")


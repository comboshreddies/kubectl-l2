#!/usr/bin/env python3
import constants as c

class PipeInput():
    base_types = [ c.P_COMMAND, c.P_CONTEXT, c.P_FORMAT, 
        c.P_KCONF, c.P_KIND, c.P_NAME, c.P_NAMESPACE, 
        c.P_NAMESPACE, c.P_NAMESPACED]
    # reset_opt = [ c.P_COMMAND, c.P_KIND, c.P_CONTEXT, c.P_KCONF ]
    reset_opt = [ c.P_COMMAND, c.P_KIND, c.P_CONTEXT, c.P_KCONF ]
    all_types = base_types + [ c.P_GET, c.P_OPTIONS ]

    def __init__(self):
        self.p = {}
        for i in self.all_types:
            self.p[i] = c.P_UNKNOWN

    def reset(self):
        for i in self.all_types:
            self.p[i] = c.P_UNKNOWN   
 
    def check_line(self,line):
        if line.startswith(f"#{c.PLUGIN_NAME}:"):
            self.parse(line)

    def parse(self,line):
        if line.startswith(f"#{c.PLUGIN_NAME}:"):
            line = line[len(f"#{c.PLUGIN_NAME}:"):]
            for i in self.base_types:
                if line.startswith(f"{i}: "):
                   self.p[i] = line[len(i) + 2: -1]
                if i in self.reset_opt:
                   self.p[c.P_OPTIONS] = ""
            if self.p[c.P_COMMAND] == "get" and line.startswith(f"{c.P_OPTIONS}: "):
                if self.p[c.P_OPTIONS] == c.P_UNKNOWN:
                    self.p[c.P_OPTIONS] = " " + line[len(c.PIPE_OPT_IN) + 2: -1]
                else:
                    self.p[c.P_OPTIONS] += " " + line[len(c.PIPE_OPT_IN) + 2: -1]
            if self.p[c.P_COMMAND] == "get" and line.startswith(f"{c.P_GET}: "):
                self.p[c.P_GET] = line[len(c.P_GET) + 2: -1]
            return True
        return False

    def get_all(self):
        return self.p

    def get(self,key):
        if key in self.p:
            return self.p[key]
        return False

    def dump(self):
        print("-- pipe_input:")
        print(self.p)


#!/usr/bin/env python3

class KctlCommand():
    def __init__(self, exec):
        self.exec = exec
        self.plugins = [] 
        self.commands = []
        self.gettable_resources = {}
        self.command_options = {}
        self.options = []

    def dump_cache(self):
        print("# KctlCommand dump:")
        print("#  plugins:")
        print(self.plugins)
        print("#  commands:")
        print(self.commands)
        print("#  gettable resources:")
        print(self.gettable_resources)
        print("#  command options")
        print(self.command_options)
        print("#  options:")
        print(self.options)

    def available_plugins(self):
        """load available kubectl plugins"""
        if self.plugins:
            return self.plugins 
        exec_args = ["kubectl", "plugin", "list"]
        result = self.exec.base(exec_args)
        if not result:
            return
        command_output = result.stdout
        lines = command_output.split("\n")
        for line in lines:
            if "/kubectl-" in line:
                offset = line.rindex("/kubectl-") + len("/kubectl-")
                self.plugins.append(line[offset:])
        return self.plugins

    def fetch_kubectl_commands(self):
        """reads available kubectl commands"""
        if self.commands:
            return self.commands
        exec_args = ["kubectl"]
        result = self.exec.base(exec_args)
        if not result:
            return
        command_output = result.stdout
        lines = command_output.split("\n")
        cmd_list = []
        skip = False
        for line in lines:
            if line == "Subcommands provided by plugins:":
                skip = True
            if line == "Usage:":
                break
            if line == "":
                skip = False
            if skip:
                continue
            if line and line[-1] != ":" and line[:2] == "  ":
                words = line.split()
                cmd_list.append(words[0])
        self.commands = cmd_list
        return cmd_list
    
    def fetch_kubectl_gettable_resources(self,switches=""):
        """reads gettable resources"""
        exec_args = [ "kubectl" ]
        if switches:
            exec_args +=  switches 
        exec_args += [ "api-resources", "--verbs=get,list", "--no-headers" ]
        exec_key = " ".join(exec_args)
        if exec_key in self.gettable_resources:
            return self.gettable_resources[exec_key]
        result = self.exec.base(exec_args)
        if not result:
            return
        command_output = result.stdout
        lines = command_output.split("\n")
        res_list = []
        for line in lines:
            sublist = []
            words = line.split()
            if len(words) == 5:
                sublist = words
            elif len(words) == 4:
                sublist = [words[0], "", words[1], words[2], words[3]]
            if sublist:
                res_list.append(sublist)
        self.gettable_resources[exec_key] = res_list
        return res_list

    # improve , include default value, example -w
    # ./render.py --context=minikube  get po,svc,no  busybox1-7f7f64dd8d-ltp6x -w false
    # we might need to pass not just default, but number of args, -A expect no arg
    # -w might but does not need to, maybe type of arg
    # ./render.py --context=minikube  get po,svc,nox  -A -w
    def fetch_kubectl_command_options(self, cmd, switches=""):
        """get available kubectl options for specific command"""
        exec_args = [ "kubectl" ]
        if switches:
            exec_args += switches 
        exec_args += [ cmd , "-h" ]
        exec_key = " ".join(exec_args)
        if exec_key in self.command_options:
            return self.command_options[exec_key]
        result = self.exec.base(exec_args)
        if not result:
            return
        command_output = result.stdout
        lines = command_output.split("\n")
        opt_dict = {}
        skip = True
        for line in lines:
            if line == "Options:":
                skip = False
            if line == "Usage:":
                break
            if skip:
                continue
            left_part = line.split(":")[0]
            words = left_part.split()
            if len(words) > 0 and words[0][0] == "-":
                prev_word = ""
                for word in words:
                    if word[0] == "-" and word[0:2] != "--" and word[-1] == ",":
                        prev_word = word[:-1]
                        #opt_list.append(word[:-1])
                    if word[0:2] == "--" and "=" in word:
                        right_part = word[word.index("=")+ 1:]
                        if right_part == "''" :
                            right_part = ''
                        opt_dict[prev_word] = right_part
                        opt_dict[ word[: word.index("=")] ] = right_part
        self.command_options[exec_key] = opt_dict
        return opt_dict

    def fetch_kubectl_options(self):
        """read available kubectl options"""
        exec_args = ["kubectl", "options"]
        if self.options:
            return self.options
        result = self.exec.base(exec_args)
        if not result:
            return
        command_output = result.stdout
        lines = command_output.split("\n")
        opt_dict = {}
        for line in lines:
            left_part = line.split(":")[0]
            words = left_part.split()
            if len(words) > 0 and words[0][0] == "-":
                for word in words:
                    short_present = ''
                    if word[0] == "-" and word[0:2] != "--" and word[-1] == ",":
                        opt_dict[word[0:-1]] = ''
                        short_present = word[0:-1]
                    if word[0:2] == "--" and "=" in word:
                        left_part = word[: word.index("=")]
                        right_part = word[word.index("=") + 1:]
                        if "''" == right_part:
                            right_part = ""
                        else:
                            split_right = right_part.split("'")
                            if len(split_right) > 2:
                                right_part = right_part.split("'")[1]
                        opt_dict[left_part] = right_part
                        if short_present:
                            opt_dict[short_present] = right_part
        self.options = opt_dict
        return opt_dict
       

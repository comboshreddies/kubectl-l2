#!/usr/bin/env python3
import sys
import os
from stat import S_ISFIFO

import PipeInput as PI
import SystemExec as SE 
import StdinRecollector as sr
import Content as CO
import Headers as HD 
import KctlCommand as KCMD
import description as desc
import constants as c

DEBUG=True
#DEBUG=False
tprint = print

# TODO - decompose to small functions, consider more complex state structure
# then passig that to functions/methods

def detect_input():
    """reports process input type"""
    if sys.stdin.isatty():
        return "terminal"
    if S_ISFIFO(os.fstat(0).st_mode):
        return "fifo"
    return "pipe"

def detect_output():
    """reports process output type"""
    if sys.stdout.isatty():
        return "terminal"
    return "pipe"


def check_is_ctx_needed(cmd_k_opts):
    pipe_ctx_is_needed = False
    if "--context" in cmd_k_opts:
        if "{{ctx}}" in cmd_k_opts["--context"]:
            pipe_ctx_is_needed = True
    if "{{?x:ctx}}" in cmd_k_opts:
        pipe_ctx_is_needed = True
    return pipe_ctx_is_needed


def check_is_kc_needed(cmd_k_opts):
    pipe_kc_is_needed = False
    if "--kubeconfig" in cmd_k_opts:
        if "{{kc}}" in cmd_k_opts["--kubeconfig"]:
             pipe_kc_is_needed = True
    if "{{?x:kc}}" in cmd_k_opts:
        pipe_kc_is_needed = True
    return pipe_kc_is_needed


def check_is_ns_needed(cmd_k_opts):
    pipe_ns_is_needed = False
    if "-n" in cmd_k_opts:
         if "{{ns}}" in cmd_k_opts["-n"]:
             pipe_ns_is_needed = True
    if "--namespace" in cmd_k_opts:
         if "{{ns}}" in cmd_k_opts["--namespace"]:
             pipe_ns_is_needed = True
    if "{{?x:ns}}" in cmd_k_opts:
         pipe_ns_is_needed = True
    return pipe_ns_is_needed


def filter_out_switches(cmd_k_opts):
    switches = []
    for key in cmd_k_opts:
        if key not in ["{{?x:ctx}}","{{?x:ns}}","{{?x:kc}}"]:
            if cmd_k_opts[key] not in ["{{ctx}}","{{kc}}","{{ns}}"]:
                switches += [  key, cmd_k_opts[key] ]
    return switches


def filter_out_objects(objs,k_gettable):
    new_objs = []
    for i in objs:
        found = False
        for j in k_gettable:
            # DEBUG and tprint(j)
            # DEBUG and tprint(j[1], j[0].lower(), j[4].lower())
            if j and i.lower() in [j[1], j[0].lower(), j[4].lower()]:
                found = True
                new_objs.append(i)
                break
        if not found:
            tprint("not correct kind, removing: ",i) # or warning ?
    return new_objs

def get_final_needs(pipe_needed,pi,cont):
    final_needs = {}
    final_needs['kind'] = False
    if pipe_needed['kind']:
        temp = pi.get('kind')
        if temp and temp != "_unknown_":
            final_needs['kind'] = temp
        else:
            temp = cont.get('KIND')
            if temp:
                final_needs['kind'] = temp
        if not final_needs['kind']:
            DEBUG and tprint("kind needed but not available")
            return False
    
    final_needs['name'] = False
    if pipe_needed['name']:
        temp = pi.get('name')
        if temp and temp != "_unknown_":
            final_needs['name'] = temp
        else:
            temp = cont.get('NAME')
            if temp:
                final_needs['name'] = temp
        if not final_needs['name']:
            DEBUG and tprint("name needed but not available")
            return False

    final_needs['namespace'] = False
    if pipe_needed['namespace']:
        temp = pi.get('namespace')
        if temp and temp != "_unknown_":
            final_needs['namespace'] = temp
        else:
            temp = cont.get('NAMESPACE')
            if temp:
               final_needs['namespace'] = temp
            else:
               if pi.get('command') == 'get' and pi.get('kind') in ['ns','namespace','Namespace']:
                   final_needs['namespace'] = cont.get('NAME')
        if not final_needs['namespace']:
            DEBUG and tprint("ns is needed but not available")
            return False

    final_needs['context'] = False
    if pipe_needed['context']:
        temp = pi.get('context')
        if temp and temp != "_unknown_" :
            final_needs['context'] = pi.get('context')
        else:
            temp = cont.get('NAME')
            if pi.get('command') == "cgc" and temp:
                final_needs['name'] = temp
        if not final_needs['context']: 
            DEBUG and tprint("context is needed but not available")
            return False

    final_needs['kubeconfig'] = False
    if pipe_needed['kubeconfig']:
        temp = pi.get('kubeconfig')
        if temp and pi.get('kubeconfig'):
            final_needs['kubeconfig'] = temp
        else:
            temp = cont.get('FILE')
            if temp:
                final_needs['kubeconfig'] = temp
        if not final_needs['kubeconfig']:
            DEBUG and tprint("kubeconfig needed but not available")
            return False
    return final_needs

def render_switches(args,opts):
    opts_seen = {}
    args_left = []
    i = 0 
    while i < len(args):
        consume_plus_one = 0 
        left_part = args[i]
        if len(args) > i + 1:
           right_part = args[i+1]
        else:
           right_part = ""
        if "=" in args[i][:-1]:
            eq_index = args[i][:-1].index("=")
            left_part = args[i][:eq_index]
            right_part = args[i][eq_index + 1 :]
        # tprint("--",left_part,right_part)
        if left_part in opts:
            if ((left_part[0] == "-" and len(left_part) == 2) or (left_part[:2] == "{{" ) ) and opts[left_part] in ['true','false']:
                opts_seen[left_part] = ""
            elif right_part:
                if "=" not in args[i]:
                    consume_plus_one = 1
                opts_seen[left_part] = right_part
        else:
            args_left.append(args[i])
        i += 1 + consume_plus_one 
    return args_left,opts_seen


def render_cmd(args,kcmd):
    k_plugins = kcmd.available_plugins()
    k_commands = kcmd.fetch_kubectl_commands()
    k_options = kcmd.fetch_kubectl_options()
    # fetch_kubectl_command_options
    present_options = {}
    present_command = ""
    cmd_options = {}
    k_options["{{?x:ctx}}"] = "false"
    k_options["{{?x:ns}}"] = "false"
    k_options["{{?x:kc}}"] = "false"
    # tprint(k_options)
    args2nd,cmd_k_opts = render_switches(args,k_options)
    switches = filter_out_switches(cmd_k_opts)
    if len(args2nd) < 1:
        # no cmd return
        return "not enough args, no command",cmd_k_opts,"",[],{},{}
    command = args2nd[0]
    k_cmd_opts = kcmd.fetch_kubectl_command_options(command,switches=switches)
    k_gettable = kcmd.fetch_kubectl_gettable_resources(switches=switches)
    k_gettable.append(["{{kind}}","{{k}}","line-plugin","true","{{KIND}}"] )
    if len(args2nd) < 2:
        # no objs return
        return "not enough args, no resource kinds",cmd_k_opts,command,[],{},{}
    cmd_all = args2nd[1:]
    cmd_args,cmd_k_cmd_opts = render_switches(cmd_all,k_cmd_opts)
    if len(cmd_args) > 0:
        if '/' in cmd_args[0] or "{{name}}" in cmd_args[0]:
            return False,cmd_k_opts,command,[],cmd_k_cmd_opts,cmd_args
        else:
            objs = cmd_args[0].split(",")
            new_objs = filter_out_objects(objs,k_gettable)
            return False,cmd_k_opts,command,new_objs,cmd_k_cmd_opts,cmd_args[1:]
    else:
        return False,cmd_k_opts,command,[],cmd_k_cmd_opts,cmd_args

def check_is_kind_needed(objs,cmd_args):
    pipe_needed_kind = False
    if not objs:
        for item in cmd_args:
            if "{{kind}}" in item:
                pipe_needed_kind = True
                break
    else:
        for item in objs:
            if "{{kind}}" in item:
                pipe_needed_kind = True
                break
    return pipe_needed_kind

def check_is_name_needed(cmd_args):
    pipe_needed_name = False
    for item in cmd_args:
        if "{{name}}" in item:
            pipe_needed_name = True
            break
    return pipe_needed_name

def set_pipe_needed(objs,cmd_args,cmd_k_opts):
    pipe_needed = {}
    pipe_needed['kind'] = check_is_kind_needed(objs,cmd_args)
    pipe_needed['name'] = check_is_name_needed(cmd_args)
    pipe_needed['namespace'] = check_is_ns_needed(cmd_k_opts)  
    pipe_needed['kubeconfig'] = check_is_kc_needed(cmd_k_opts)
    pipe_needed['context'] = check_is_ctx_needed(cmd_k_opts)
    return pipe_needed

def get_offer_used(pipe_needed,pi,cmd_k_opts):
    offer_used = {}
    for item in pipe_needed:
        if not pipe_needed[item] and pi.get(item): # pipe does not need, check if there is an offer
            #tprint("offered " , item, pi.get(item))
            # check item mappings
            for switch in desc.switch_2_tag:
                if item == desc.switch_2_tag[switch]:
                # check if desc.tag_2_switch[item] is in
                    if switch not in cmd_k_opts and pi.get(item) != "_unknown_":
                        offer_used[item] = pi.get(item)
    DEBUG and tprint("OfferUsed: ",offer_used) 
    return offer_used 

# decide what to print
# for example get ns returns namespaces as name so no ns is needed
# but in other cases ns is usefull if specified
# api-r returns kind, so no kind is needed
# cgc returns NAME context (no context)
# kci returns FILE for kc-file
# get -A returns namespace
# other gets do not
# kctl -n test-run get all returns pod/podname svc/svcname
# other gets do not kubectl get all does not include all resource types, such as Secrets, ConfigMaps, PersistentVolumes, or Custom Resource Definitions
# conclusive point would be that maybe in generic terms, for se.print_args
# it might be ok to post filter to figure out headers, but if headers
# are not constant (for example kubectl  get all -A  have multiple headers)
# then post filter should check/verify whole printout
# check if "-o" in cmd_k_cmd_opts #def pass_output_format(args):

def out_pipe_print(command,new_opts,new_objs,cmd_k_cmd_opts):
   DEBUG and tprint(new_opts)
   tprint("#line:command:" + command)
   if '--context' in new_opts:
       tprint("#line:context:"+ new_opts['--context'])
   if '--kubeconfig' in new_opts:
       tprint("#line:kubeconfig:" + new_opts['--kubeconfig'])
   if '-n' in new_opts:
       tprint("#line:namespace:" + new_opts['-n'])
   if '--namespace' in new_opts:
       tprint("#line:namespace:" + new_opts['--namespace'])
   if new_objs:
       tprint("#line:kind:" + ",".join(new_objs))
   # name ? cmd_args ?
    
   if "-o" in cmd_k_cmd_opts:
       DEBUG and tprint("#line:" + c.P_FORMAT + ":" + f"{cmd_k_cmd_opts['-o']}")
   else:
       DEBUG and tprint("#line:" + c.P_FORMAT + ":" + "_default_")


def rend01():
    se = SE.SystemExec()
    kcmd = KCMD.KctlCommand(se)
    prev_final_args = []
    if len(sys.argv) < 2:
         tprint("not enough args")
         return "error"
    error,cmd_k_opts,command,objs,cmd_k_cmd_opts,cmd_args = render_cmd(sys.argv[1:],kcmd)
    # tprint(desc.description[command])
    if error: # to function ?
       if command and command in desc.description:
           for i in desc.description[command]["needs"]:
               if not desc.description[command]["needs"][i]["auto-inject"]:
                   tprint(error)
                   return
               else:
                   DEBUG and tprint("autoinject: ",i)
                   if len(cmd_args) and '/' in cmd_args[0]:
                       DEBUG and tprint("skip inject")
                   else:
                       objs.append("{{"+i+"}}")
       else:
           tprint(error)
           return
    DEBUG and tprint("kctlOpts: ",cmd_k_opts)
    DEBUG and tprint("CMD: ",command)
    DEBUG and tprint("OBJS: ",objs) # kind
    DEBUG and tprint("cmdOpts: ",cmd_k_cmd_opts)
    DEBUG and tprint("cmdArgs: ",cmd_args)
    # tprint(desc.description[command])

    slash_in_cmd_args = False
    for item in cmd_args:
        if '/' in item:
            slash_in_cmd_args = True

    # check needs -> all to function ?
    if len(cmd_args) and not slash_in_cmd_args:
        if command and command in desc.description:
            for i in desc.description[command]["needs"]:
                # tprint(i,desc.description[command]["needs"][i])
                if not objs and desc.description[command]["needs"][i]["auto-inject"]:
                    objs.append("{{" + i + "}}")

    DEBUG and tprint("OBJS: ",objs) # kind

    pipe_needed = set_pipe_needed(objs,cmd_args,cmd_k_opts)

    DEBUG and tprint("PNEED1_: ",pipe_needed)

    pi = PI.PipeInput()
    hd = HD.Headers()
    cont = CO.Content()
    line_num = 0
    if detect_input() == "fifo": 
        for line in standard_input:
            DEBUG and tprint("LINE START ",line,end="")
            if pi.parse(line): # detect_in_plugin_content(p_in,line)
                # check is commandd plugin
                # check command and flow , break on illegal flow, needs current command
                line_num = 0
                continue
            if line_num == 0 and line.isupper():
                pos,col = hd.parse(line)
                DEBUG and print(pos,col)
                line_num = 1
                continue
            line_num += 1
            DEBUG and print(line_num)
            DEBUG and tprint("========")
            DEBUG and tprint("LINE: ",line)
            DEBUG and pi.dump()
            DEBUG and hd.dump()
            content = cont.read_row_from_line(hd.get_position(), hd.get_columns(), line)
            DEBUG and tprint("CONTENT: ",content)
    
            final_needs = get_final_needs(pipe_needed,pi,cont)
            if not final_needs:
                return
    
            #tprint("final needs analysis complete")
            DEBUG and tprint("FinNeed: ",final_needs)
            #tprint("now pipe offers check")
            #pi.dump()
            DEBUG and tprint("print headers")
            DEBUG and tprint("recollect and exec command")
    
            # DISCUSSION: what about name and kind ?
            # kind is auto injected with need/auto-inject
            # name is should or should not be auto injected if offered?
            # ratio: as kind is needed if missed it is auto-injected with {{kind}}
            #   as name is not needed, one can put {{name}} but if it is not there
            #   this is a way to opt out (ie not tu use name)
    
            # DISCUSSION:
            # consider adding -_context -_kubeconfig -_namespace to switch off auto inject
            # or adding extended switch --no-auto-inject  ?
    
            DEBUG and tprint("PNEED2Ofr: ",pipe_needed)
            
            ### detect not needed, but might_use pipe offers
            offer_used = get_offer_used(pipe_needed,pi,cmd_k_opts)

            DEBUG and print("FNF: ",final_needs)
            ### if not needed final_needs kind should be objs if any
            if "kind" in final_needs and not final_needs["kind"] and objs:
                final_needs["kind"] = ",".join(objs)
    
            # check kctlOpts
 
            DEBUG and print("FNF: ",final_needs)
            DEBUG and print("FNO: ",objs)

            # refine final_needs , use those that are needed and resolved
            final = {}
            for item in final_needs: # remove False
               if final_needs[item]:
                   final[item] = final_needs[item]

            if 'kind' in final:
                DEBUG and print("FK: ",final["kind"])
            # inject kind from pipe content input if there is, those are injected in final
            new_obj1 = []
            if 'kind' in final:
                for item in cont.get_all():
                    for obj in final['kind'].split(","):
                        if obj[0:2] == "{{" and obj[-2:] == "}}" and obj[2:-2] == item:
                            new_obj1.append(cont.get(item))
                        elif obj not in new_obj1:
                            new_obj1.append(obj)
            final['kind'] = ','.join(new_obj1) 

            DEBUG and print("FFF: ",final)
            new_opts = {}
            for item in cmd_k_opts:
                if item == "{{?x:ctx}}":
                    if 'context' in final:
                        new_opts['--context'] = final['context']
                if item == "--context" and cmd_k_opts[item] == "{{ctx}}" :
                    if cmd_k_opts[item] == "{{ctx}}" and 'context' in final:
                        new_opts['--context'] = final['context']
                    else:
                        new_opts['--context'] = cmd_k_opts[item] 
                if item == "{{?x:kc}}":
                    if 'kubeconfig' in final:
                        new_opts['--kubeconfig'] = final['kubeconfig']
                if item == "--kubeconfig":
                    if cmd_k_opts[item] == "{{kc}}" and 'kubeconfig' in final:
                        new_opts['--kubeconfig'] = final['kubeconfig']
                    else:
                        new_opts['--kubeconfig'] = cmd_k_opts[item]
                if item == "{{?x:ns}}":
                    if 'namespace' in final:
                        new_opts['-n'] = final['namespace']
                if item in ["-n","--namespace"]:
                    if cmd_k_opts[item] == "{{ns}}" and 'namespace' in final:
                        new_opts['-n'] = final['namespace']
                    else:
                        new_opts['-n'] = cmd_k_opts[item]

            # not offer but pipe flow override/inject in get ns case
            if command == "get" and pi.get('kind') == "ns":
                if '-n' not in cmd_k_opts and '--namespace' not in cmd_k_opts:
                        new_opts['-n'] = cont.get('NAME')

            # inject offers
            for item in offer_used:
                new_opts[desc.tag_2_switch[item]] = offer_used[item]

            new_cmd_args = []
            for item in cmd_args:
                item_to_append = ""
                if "{{kind}}" in item and 'kind' in final_needs:
                    item = item.replace("{{kind}}",final_needs['kind'])
                    DEBUG and pi.dump()
                    DEBUG and cont.dump()
                    # TODO rethink what is the order and priority
                    if 'name' in final:
                        DEBUG and tprint("final")
                        item_to_append = item.replace("{{name}}",final['name'])
                    elif pi.get('name') != '_unknown_':
                        DEBUG and tprint("pi")
                        item_to_append = item.replace("{{name}}",pi.get('name'))
                    elif cont.get('NAME'):
                        DEBUG and tprint("cont")
                        item_to_append = item.replace("{{name}}",cont.get('NAME'))
                elif "{{?:name}}" in item:
                    if 'name' in final:
                        DEBUG and tprint("final")
                        item_to_append = item.replace("{{?:name}}",final['name'])
                    elif pi.get('name') != '_unknown_':
                        DEBUG and tprint("pi")
                        item_to_append = item.replace("{{?:name}}",pi.get('name'))
                    elif cont.get('NAME'):
                        DEBUG and tprint("cont")
                        item_to_append = item.replace("{{?:name}}",cont.get('NAME'))
                    else:
                        item_to_append = item.replace("{{?:name}}","")
                if item_to_append:
                    item = item_to_append
                for key in pi.get_all():
                    if '{{'+key+'}}' in item and pi.get(key) != "_unknown_":
                        item = item.replace("{{"+key+"}}",pi.get(key))
                for key in cont.get_all():
                    if '{{'+key+'}}' in item : # and cont.get(key) != "_unknown_":
                        item = item.replace("{{"+key+"}}",cont.get(key))
                    if '{{'+key.lower()+'}}' in item:
                        item = item.replace("{{"+key.lower()+"}}",cont.get(key))
                for key in pi.get_all():
                    if '{{'+key+'}}' in item and pi.get(key) != "_unknown_":
                        item = item.replace("{{"+key+"}}",pi.get(key))
                DEBUG and print("NCMDAf: ",item)
                new_cmd_args.append(item)
            DEBUG and print("NCMDAfx: ",new_cmd_args)
    
            DEBUG and tprint("NewOpts: ",new_opts)
            DEBUG and tprint(command)
            DEBUG and tprint(cmd_k_cmd_opts)
            DEBUG and tprint(new_cmd_args)
   
            # finalization 
            final_args = []
     
            DEBUG and print("NO2 : ",new_opts) 
            final_args.append("kubectl")
            for item in new_opts:
                if new_opts[item]:
                    final_args.append(item)
                    final_args.append(new_opts[item])
                else:
                    final_args.append(new_opts[item])
            final_args.append(command)

            new_objs=[]
            if objs:
                for item in objs:
                    if '{{kind}}' in item:
                        if 'kind' in final:
                            new_objs.append(final['kind'])
                            continue
                    new_objs.append(item)
                final_args.append(",".join(new_objs))

            for item in cmd_k_cmd_opts:
                if cmd_k_cmd_opts[item]:
                    final_args.append(item)
                    final_args.append(cmd_k_cmd_opts[item])
                else:
                    final_args.append(item)

            for item in new_cmd_args:
                final_args.append(item)
           
            DEBUG and tprint("FA: ",final_args)
            DEBUG and tprint("FA: "," ".join(final_args))
            if prev_final_args == final_args:
                continue
            #tprint(detect_output())
            if detect_output() == "pipe":
               out_pipe_print(command,new_opts,new_objs,cmd_k_cmd_opts)
            se.print_args(final_args)
            prev_final_args=final_args
    else: # detect_input() != "fifo":
        new_args= ['kubectl'] + sys.argv[1:]
        if detect_output() == "pipe":
           out_pipe_print(command,cmd_k_opts,objs,cmd_k_cmd_opts)
        se.print_args(new_args)

standard_input = sr.StdinRecollector()

rend01()
#cmd_k_opts,command,objs,cmd_k_cmd_opts,cmd_args = render_cmd(sys.argv,KCMD.KctlCommand(SE.SystemExec()))
#print(cmd_k_opts)
#print(command)
#print(objs) # kind
#print(cmd_k_cmd_opts)
#print(cmd_args)




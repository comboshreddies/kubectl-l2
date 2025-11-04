#!/usr/bin/env python3

switch_2_tag = {
  "-n" : "namespace",
  "--namespace" : "namespace",
  "--context" : "context",
  "--kubeconfig" : "kubeconfig"
}

tag_2_switch = {
  "namespace" : "-n",
  "context" : "--context",
  "kubeconfig" : "--kubeconfig"
}

description = { 
"get" : {
   "matching" : [ "top", "get" ],
   "needs" : { 
      "kind" : { "type" : "argument", "multiple" : True, "separator" : ",", "auto-inject" : True } 
   },
   "might_use" : { 
      "kubeconfig" : { "type" : "switch", "switch" : "--kubeconfig", "auto-inject" : True, "injectIf" : ["ifPassed","notPresent"] },
      "context" : { "type" : "switch", "switch" : "--context", "auto-inject" : True, "injectIf" : ["ifPassed","notPresent"] },
      "namespace" : { "type" : "switch", "switch" : "-n", "auto-inject" : "ifPassedAndNotPresent", "injectIf" : ["ifPassed","notPresent"]},
      "name" : { "type" : "argument", "auto" : False, "multiple" : True, "auto-inject" : True, "injectIf" : ["ifPassed","notPresent","kindPresent"] },
   },
   "provides" : { 
       "NAME" : { "type" : "always", "condition" : "default format", "verify" : True },
       "NAMESPACE" : { "type" : "optional", "condition" : "if namespaced" },
       "_others" : { "type" : "optional" }
   }
},
"api-resources" : {
   "needs" : { },
   "might_use" : {
      "COLUMN_NAME" : { "type" : "optional", "default" : "NAME" },
      "REGEXP" : { "type" : "optional" }
   },
   "provides" : { 
      "NAME" : { "type" : "always", "condition" : "default format", "verify" : True },
      "SHORTNAME" : { "type" : "always", "condition" : "default format", "verify" : True },
      "APIVERSION" : { "type" : "always", "condition" : "default format", "verify" : True },
      "NAMESPACED" : { "type" : "always", "condition" : "default format", "verify" : True },
      "KIND" : { "type" : "always", "condition" : "default format", "verify" : True }
   }
},
"cgc" : {
   "needs" : { },
   "might_use" : {
      "COLUMN_NAME" : { "type" : "argument", "optional" : True, "default" : "NAME", "needs" : "REGEXP" },
      "REGEXP" : { "type" : "argument", "multiple" : True, "optional" : True }
   },
   "provides" : {
      "CURRENT" : { "type" : "always", "condition" : "default format", "verify" : True }, 
      "NAME" : { "type" : "always", "condition" : "default format", "verify" : True },
      "CLUSTER" : { "type" : "always", "condition" : "default format", "verify" : True },
      "AUTHINFO" : { "type" : "always", "condition" : "default format", "verify" : True },
      "NAMESPACE" : { "type" : "always", "condition" : "default format", "verify" : True }
   },
   "maps" : { "NAME" : "CONTEXT" }
},
"kcf" : {
   "needs" : {
      "filepath" : { "type" : "argument" , "optional" : False, "multiple" : True }
   },
   "provides" : {
      "FILE" : { "type" : "always", "verify" : True }
   }
}
}

transitions = {
"cgc" : { "NAME" : "CONTEXT" }
}


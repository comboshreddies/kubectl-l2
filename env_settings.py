import os
import constants as c

P_IGNORE_ERRORS = os.getenv(f"{c.PLUGIN_UNAME}_IGNORE_ERRORS") or False
P_DISABLE_CACHE = os.getenv(f"{c.PLUGIN_UNAME}_DISABLE_CACHE") or False
P_DEBUG = os.getenv(f"{c.PLUGIN_UNAME}_DEBUG") or False



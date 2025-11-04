import sys
import constants as c

def l_print_t(p_type, arg):
    """type print to stdout"""
    print(f"#{c.PLUGIN_NAME}:{p_type}: {arg}", flush=True)


def l_print_e(p_type, arg):
    """type print to stderr"""
    print(f"#{c.PLUGIN_NAME}:{p_type}: {arg}", flush=True, file=sys.stderr)


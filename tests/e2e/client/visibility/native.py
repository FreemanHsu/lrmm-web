"""Run the real rc7 tab switch without Playwright's default focused-page override."""
import argparse
import os
import sys

from ..extension.lifecycle import native_tabs
from .checks import group_name


if __name__ == '__main__':
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('group', type=group_name)
    args = parser.parse_args()
    sys.exit(native_tabs(__package__ + '.main', 'rc7high', args.group))

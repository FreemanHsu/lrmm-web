"""Launch the same benchmark in a fixed window on the Mac main display."""
from . import run

POSITION='--window-position=100,100'


def matching(args, positioned):
    if args == run.CHROME_ARGS:
        return not positioned
    if args == [*run.CHROME_ARGS, POSITION]:
        return positioned
    raise ValueError('Unexpected Chrome arguments, check the original run')


if __name__=='__main__':
    run.CHROME_ARGS = [*run.CHROME_ARGS, POSITION]
    run.main()

import sys

from .colors import green, red
from .diff import _inline_diff
from .engine import apply_rules


def pipe_mode(rules, show_diff=False, diff_full=False):
    try:
        for line in sys.stdin:
            result = apply_rules(line, rules)
            if show_diff:
                if result != line:
                    a = line.rstrip('\n')
                    b = result.rstrip('\n')
                    if diff_full:
                        print(red("- " + a), file=sys.stderr)
                        print(green("+ " + b), file=sys.stderr)
                    else:
                        before_fmt, after_fmt = _inline_diff(a, b)
                        print(red("- ") + before_fmt, file=sys.stderr)
                        print(green("+ ") + after_fmt, file=sys.stderr)
            else:
                sys.stdout.write(result)
    except KeyboardInterrupt:
        pass
    except BrokenPipeError:
        sys.stderr.close()

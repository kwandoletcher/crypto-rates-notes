"""Known-answer fixture for refusal_trace.py. Each raise line ends with a KAT marker giving the result the tracer must
report for it: status/kind. The test module test_kat_target.py decides which lines run."""
import threading


def covered(x):
    if x < 0:
        raise ValueError("negative")  # KAT covered/raise
    return x


def untested(x):
    if x > 1000:
        raise ValueError("too large")  # KAT UNTESTED/raise
    return x


def in_thread():
    box = []

    def work():
        try:
            raise RuntimeError("from a thread")  # KAT covered/raise
        except RuntimeError as exc:
            box.append(str(exc))

    t = threading.Thread(target=work)
    t.start()
    t.join()
    return box[0]


def multi_line(x):
    if x == 0:
        raise ValueError(  # KAT covered/raise
            "zero is refused, and this message spans "
            "several source lines"
        )
    return x


def one_line_if(x):
    if x is None: raise TypeError("none")  # KAT covered/one_line_if
    return x


def reraise(x):
    try:
        return 1 // x
    except ZeroDivisionError:
        raise  # KAT covered/reraise

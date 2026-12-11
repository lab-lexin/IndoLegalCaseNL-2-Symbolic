"""Mirror download output to its terminal and durable log."""

class ProgressLog:
    """Keep the Hub client's progress visible in tmux and retain it on disk."""

    def __init__(self, terminal, log):
        self.terminal, self.log = terminal, log

    def write(self, text):
        self.terminal.write(text)
        self.log.write(text)
        self.flush()
        return len(text)

    def flush(self):
        self.terminal.flush()
        self.log.flush()

    def isatty(self):
        return False



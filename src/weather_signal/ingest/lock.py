"""The exception a lock holder raises when another process already holds it."""


class Busy(Exception):
    """Another process holds the lock; this one sends nothing."""

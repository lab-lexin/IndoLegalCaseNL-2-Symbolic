"""Safe input/configuration categories shared across experiment components."""


class InputError(ValueError):
    """A safe category, without source content or credentials in the message."""

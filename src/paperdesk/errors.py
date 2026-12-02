class DeskError(Exception):
    """Base error for expected desk failures."""


class ConfigError(DeskError):
    """Raised when mode or limits are not usable."""


class DataError(DeskError):
    """Raised when local bar files cannot be used."""

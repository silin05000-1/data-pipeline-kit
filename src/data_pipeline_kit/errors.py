"""Custom exceptions for the data pipeline."""


class PipelineError(Exception):
    """Base error for pipeline failures."""


class InputError(PipelineError):
    """Raised when input files are missing or invalid."""


class ValidationError(PipelineError):
    """Raised when data does not satisfy required rules."""

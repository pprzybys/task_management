class DomainError(Exception):
    """Base class for all domain-specific errors."""

    pass


class TaskNotFoundError(DomainError):
    """Raised when a task is not found."""

    pass


class ProjectNotFoundError(DomainError):
    """Raised when a project is not found."""

    pass


class DeadlineConstraintError(DomainError):
    """
    Critical Constraint: Raised when a Task deadline is later than
    its associated Project deadline.
    """

    pass


class ProjectNotCompleteError(DomainError):
    """
    Dynamic Constraint: Raised when attempting to mark a project complete
    when it still has open tasks.
    """

    pass

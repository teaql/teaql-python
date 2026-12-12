"""Request-context SPI for paired KSML object identities."""
from dataclasses import dataclass
from typing import Protocol


class ObjectReferenceError(ValueError):
    def __init__(self, code):
        super().__init__(code)
        self.code = code


class ObjectReferenceIdentity(Protocol):
    @property
    def id(self) -> int: ...

    @property
    def version(self) -> int: ...


@dataclass(frozen=True)
class ObjectIdentity:
    id: int
    version: int


class ObjectReferenceCodec(Protocol):
    def protect(self, context, object_type: str, identity: ObjectReferenceIdentity) -> str: ...

    def restore(self, context, reference: str, expected_type: str) -> ObjectReferenceIdentity: ...

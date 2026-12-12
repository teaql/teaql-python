"""Optional AES-GCM codec for the tsr1 object-reference profile."""
import base64
import os
import struct
from dataclasses import dataclass

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from teaql.runtime.context import UserContext
from teaql.runtime.object_reference import ObjectIdentity, ObjectReferenceCodec, ObjectReferenceError


def _aad(name):
    if not isinstance(name, str) or not name:
        raise ValueError("Expected an object type")
    return b"teaql.secure-doc-ref.tsr1\x00" + name.encode("utf-8")


class EnvironmentAesGcmObjectReferenceCodec:
    def __init__(self):
        try:
            encoded = os.environ["TEAQL_SECURE_DOC_REF_KEY"]
            key = base64.b64decode(encoded, validate=True)
            if len(key) != 32 or base64.b64encode(key).decode("ascii") != encoded:
                raise ValueError
            self._cipher = AESGCM(key)
        except (KeyError, ValueError):
            raise ObjectReferenceError("REFERENCE_CONFIGURATION") from None

    def protect(self, context, object_type, identity):
        try:
            if type(identity.id) is not int or type(identity.version) is not int:
                raise ValueError
            plain = struct.pack(">qq", identity.id, identity.version)
            nonce = os.urandom(12)
            sealed = self._cipher.encrypt(nonce, plain, _aad(object_type))
            return "tsr1." + base64.urlsafe_b64encode(nonce + sealed).rstrip(b"=").decode("ascii")
        except Exception:
            raise ObjectReferenceError("REFERENCE_PROTECT_FAILED") from None

    def restore(self, context, reference, expected_type):
        try:
            if not isinstance(reference, str) or len(reference) != 64 or not reference.startswith("tsr1."):
                raise ValueError
            body = reference[5:].encode("ascii")
            raw = base64.b64decode(body + b"=", altchars=b"-_", validate=True)
            if len(raw) != 44 or base64.urlsafe_b64encode(raw).rstrip(b"=") != body:
                raise ValueError
            plain = self._cipher.decrypt(raw[:12], raw[12:], _aad(expected_type))
            return ObjectIdentity(*struct.unpack(">qq", plain))
        except Exception:
            raise ObjectReferenceError("REFERENCE_INVALID") from None


@dataclass(frozen=True)
class ObjectReferenceRuntime:
    codec: ObjectReferenceCodec | None = None

    def bind_context(self, context):
        return context.with_object_reference_codec(self.codec)

    def new_context(self, **options):
        return UserContext(object_reference_codec=self.codec, **options)


class ObjectReferenceRuntimeBuilder:
    def __init__(self):
        self._default = False
        self._codec = None

    def enable_default(self):
        self._default = True
        return self

    def with_codec(self, codec):
        if codec is None:
            raise TypeError("Expected an object reference codec")
        self._codec = codec
        return self

    def build(self):
        codec = self._codec
        if codec is None and self._default:
            codec = EnvironmentAesGcmObjectReferenceCodec()
        return ObjectReferenceRuntime(codec)

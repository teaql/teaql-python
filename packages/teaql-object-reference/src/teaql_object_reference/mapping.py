import logging
from enum import Enum

from teaql.core.entity_creation import EntityCreationState
from teaql.runtime.entity_json import EntityJSONError
from teaql.runtime.i18n import JsonFieldNamingProfile, ObjectLocation
from teaql.runtime.object_reference import ObjectIdentity, ObjectReferenceError


class InputMode(Enum):
    EXISTING = "existing"
    CREATE = "create"
    EITHER = "either"


class ObjectReferenceJSON:
    member = "_secureDocRef"

    def __init__(self, context, mode=InputMode.EXISTING, *, schemas=()):
        self.context = context
        self._mode = mode
        for schema in schemas:
            self.check_schema(schema, ObjectLocation(), "")

    def check_schema(self, schema, location, pointer):
        if self.context.object_reference_codec is None:
            self.fail("REFERENCE_UNAVAILABLE", location, pointer)
        if self.member in schema._query_reserved_names():
            self.fail("REFERENCE_FIELD_COLLISION", location, pointer)

    @staticmethod
    def fail(code, location, pointer):
        raise EntityJSONError(code, location, pointer, "Object reference mapping failed")

    def check_member(self, name, location, pointer):
        if name == self.member:
            self.fail("REFERENCE_FIELD_COLLISION", location, pointer)

    def write_identity(self, schema, entity, loaded, location, pointer):
        self.check_schema(schema, location, pointer)
        if getattr(entity, "_creation_state", None) is EntityCreationState.RESERVED:
            return {}
        pair = {field.kind: getattr(entity, field.native_name, None) for field in schema.fields
                if field.kind in ("id", "version") and (field.loaded_name or field.native_name) in loaded}
        missing = [name for name in ("id", "version") if pair.get(name) is None]
        if missing:
            self.warn_missing(schema, pointer, missing)
            return {}
        try:
            token = self.context.protect_object_reference(schema.ksml_type, ObjectIdentity(**pair))
        except ObjectReferenceError as error:
            self.fail(error.code, location, pointer)
        return {self.member: token}

    @staticmethod
    def warn_missing(schema, pointer, missing):
        logging.getLogger(__name__).warning("Incomplete object identity for %s at %r; missing %s",
                                            schema.ksml_type, pointer, ", ".join(missing))

    def scalar_relation(self, schema, decoding, location, pointer):
        self.check_schema(schema, location, pointer)
        if decoding:
            self.fail("REFERENCE_RAW_IDENTITY", location, pointer)
        self.warn_missing(schema, pointer, ("version",))
        return {}

    def read_identity(self, schema, pairs, names, fields, location, pointer):
        self.check_schema(schema, location, pointer)
        seen = set()
        token = None
        for name, raw in pairs:
            field = fields.get(names.get(name))
            if name != self.member and (field is None or field.kind not in ("id", "version")):
                continue
            kind = self.member
            if name == self.member:
                token = raw
            if name != self.member:
                kind = field.kind
            if kind in seen:
                self.fail("REFERENCE_DUPLICATE_MEMBER", location, pointer)
            seen.add(kind)
        if "id" in seen or "version" in seen:
            self.fail("REFERENCE_RAW_IDENTITY", location, pointer)
        def resolve_mode():
            if callable(self._mode):
                return self._mode(location)
            return self._mode

        mode = resolve_mode()
        if not isinstance(mode, InputMode):
            self.fail("REFERENCE_INPUT_MODE", location, pointer)
        if self.member not in seen:
            if mode is InputMode.EXISTING:
                self.fail("REFERENCE_REQUIRED", location, pointer)
            return {}
        if not isinstance(token, str) or not token:
            self.fail("REFERENCE_INVALID", location, pointer)
        if mode is InputMode.CREATE:
            self.fail("REFERENCE_INPUT_MODE", location, pointer)
        try:
            identity = self.context.restore_object_reference(token, schema.ksml_type)
            if type(identity.id) is not int or not 0 <= identity.id < 2**64 or (
                type(identity.version) is not int or not -(2**63) <= identity.version < 2**63):
                self.fail("REFERENCE_INVALID", location, pointer)
        except ObjectReferenceError as error:
            self.fail(error.code, location, pointer)
        keys = {f.kind: f.loaded_name or f.native_name for f in schema.fields if f.kind in ("id", "version")}
        if keys.keys() != {"id", "version"}:
            self.fail("REFERENCE_RESTORE_FAILED", location, pointer)
        return {keys["id"]: identity.id, keys["version"]: identity.version}

    def dumps(self, entity_type, value, *, many=False, profile=None, location=None):
        schema = entity_type._teaql_json_schema
        def resolve_root():
            if location is None:
                return ObjectLocation()
            return location

        root = resolve_root()
        def naming_profile():
            if isinstance(profile, str):
                return JsonFieldNamingProfile.parse(profile)
            return profile or schema.profile

        self.check_schema(schema, root, root.instance_path_for(naming_profile()))
        if many and not isinstance(value, (tuple, list)):
            raise TypeError("Expected a collection of declared entities")

        def view(item):
            if not isinstance(item, entity_type):
                raise TypeError("Expected declared entity")
            snapshot = getattr(item, "_teaql_json_view", None)
            if snapshot is not None:
                return snapshot({})
            return item
        def resolve_values():
            if many:
                return [view(item) for item in value]
            return view(value)

        values = resolve_values()
        return schema.dumps(values, mapping=self, many=many, profile=profile, location=root)

    def loads(self, entity_type, text, *, many=False, profile=None, location=None):
        schema = entity_type._teaql_json_schema
        def resolve_root():
            if location is None:
                return ObjectLocation()
            return location

        root = resolve_root()
        def naming_profile():
            if isinstance(profile, str):
                return JsonFieldNamingProfile.parse(profile)
            return profile or schema.profile

        self.check_schema(schema, root, root.instance_path_for(naming_profile()))
        return schema.loads(entity_type, text, mapping=self, many=many, profile=profile, location=root)

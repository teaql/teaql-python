"""Native test peer using the generated model's typed JSON schema contract."""
import sys

from teaql.runtime.entity_json import EntityJSONField, EntityJSONSchema
from teaql.runtime.object_reference import ObjectIdentity, ObjectReferenceError
from teaql_object_reference import ObjectReferenceJSON, ObjectReferenceRuntimeBuilder


class OrderItem:
    _teaql_json_schema = EntityJSONSchema("OrderItem", [
        EntityJSONField("id", "id", "id"), EntityJSONField("version", "version", "version"),
        EntityJSONField("quantity", "quantity", "integer")])

    def __init__(self, **fields):
        self._loaded_fields = set(fields)
        vars(self).update(fields)


def main(args):
    ctx = ObjectReferenceRuntimeBuilder().enable_default().build().new_context()
    command, *args = args
    if command == "issue":
        name, ident, version = args
        return ctx.protect_object_reference(name, ObjectIdentity(int(ident), int(version)))
    data = sys.stdin.read()
    if command == "restore":
        identity = ctx.restore_object_reference(data.rstrip("\r\n"), args[0])
        return f"{identity.id} {identity.version}"
    adapter, schema = ObjectReferenceJSON(ctx), OrderItem._teaql_json_schema
    if command == "write-json":
        return adapter.dumps(OrderItem, schema.loads(OrderItem, data))
    if command == "read-json":
        return schema.dumps(adapter.loads(OrderItem, data))
    raise ValueError("Unknown peer operation")


if __name__ == "__main__":
    try:
        print(main(sys.argv[1:]))
    except ObjectReferenceError as error:
        print(error.code, file=sys.stderr)
        sys.exit(2)

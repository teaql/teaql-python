"""Edit an existing order line through the same protected JSON a client sees."""
import argparse
import base64
import json
import os
import secrets

from models.order_item import OrderItem
from teaql_object_reference import ObjectReferenceJSON, ObjectReferenceRuntimeBuilder


def save_order_line(binding, rows, request):
    edit = binding.loads(OrderItem, request)
    current = rows.get(edit.id)
    if current is None or current.version != edit.version:
        raise ValueError("The order line has changed. Reload it before editing.")
    if not isinstance(edit.quantity, int) or not 1 <= edit.quantity <= 2_147_483_647:
        raise ValueError("Quantity must be a positive 32-bit integer.")
    current.quantity = edit.quantity
    current.version += 1
    return binding.dumps(OrderItem, current)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("quantity", type=int, nargs="?", default=5)
    quantity = parser.parse_args().quantity
    if not 1 <= quantity <= 2_147_483_647:
        parser.error("quantity must be between 1 and 2147483647")

    if "TEAQL_SECURE_DOC_REF_KEY" not in os.environ:
        os.environ["TEAQL_SECURE_DOC_REF_KEY"] = base64.b64encode(secrets.token_bytes(32)).decode("ascii")
    context = ObjectReferenceRuntimeBuilder().enable_default().build().new_context()
    binding = ObjectReferenceJSON(context)
    item = OrderItem.from_json('{"id":"8172","version":"3","quantity":2}')
    rows = {item.id: item}
    response = binding.dumps(OrderItem, item)
    print("Loaded:", response)

    form = json.loads(response)
    form["quantity"] = quantity
    request = json.dumps(form)
    print("Submitted:", request)
    print("Saved:", save_order_line(binding, rows, request))


if __name__ == "__main__":
    main()

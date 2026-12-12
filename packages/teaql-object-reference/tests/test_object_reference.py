import json
from pathlib import Path

import pytest

from teaql.core.entity_creation import EntityCreationState
from teaql.core.projection_properties import ProjectionProperties
from teaql.runtime.context import UserContext
from teaql.runtime.entity_json import EntityJSONError, EntityJSONField as Field, EntityJSONSchema
from teaql.runtime.i18n import ObjectLocation
from teaql.runtime.object_reference import ObjectIdentity, ObjectReferenceError
from teaql_object_reference import InputMode, ObjectReferenceJSON, ObjectReferenceRuntimeBuilder

KEY = "AAECAwQFBgcICQoLDA0ODxAREhMUFRYXGBkaGxwdHh8="
VECTOR = "tsr1.8PHy8_T19vf4-fr76QZDAHw60nTgCAhlcbWdSWjcDqGnUXUWqz3eO19VtUE"


class Item:
    def __init__(self, **fields):
        self._loaded_fields = set(fields)
        vars(self).update(fields)


Item._teaql_json_schema = EntityJSONSchema("OrderItem", (
    Field("object_id", "id", "id"), Field("version", "version", "version"), Field("quantity", "quantity", "integer"),
    Field("data", "data", "json"), Field("parent", "parent", "reference", lambda: Item),
    Field("children", "children", "many", lambda: Item)))


@pytest.fixture
def context(monkeypatch):
    monkeypatch.setenv("TEAQL_SECURE_DOC_REF_KEY", KEY)
    return ObjectReferenceRuntimeBuilder().enable_default().build().new_context()


def test_native_vector_nonce_authentication_and_restart(context, monkeypatch):
    identity = ObjectIdentity(-(2**63), 2**63-1)
    assert context.restore_object_reference(VECTOR, "order_item") == identity
    first = context.protect_object_reference("order_item", identity)
    second = context.protect_object_reference("order_item", identity)
    assert first != second and len(first) == len(second) == 64
    fresh = ObjectReferenceRuntimeBuilder().enable_default().build().new_context()
    for _ in range(2):
        assert fresh.restore_object_reference(first, "order_item") == identity
    for invalid, name in [(VECTOR, "OrderItem"), (VECTOR[:-1], "order_item"),
                          (VECTOR[:-1] + "F", "order_item"), ("tqr1." + VECTOR[5:], "order_item"),
                          ("tsr1.A" + VECTOR[6:], "order_item")]:
        with pytest.raises(ObjectReferenceError, match="REFERENCE_INVALID"):
            fresh.restore_object_reference(invalid, name)
    monkeypatch.setenv("TEAQL_SECURE_DOC_REF_KEY", "A" * 43 + "=")
    with pytest.raises(ObjectReferenceError, match="REFERENCE_INVALID"):
        ObjectReferenceRuntimeBuilder().enable_default().build().new_context().restore_object_reference(first, "order_item")
    assert fresh.restore_object_reference(first, "order_item") == identity
    assert fresh.restore_object_reference(fresh.protect_object_reference(" ", identity), " ") == identity


@pytest.mark.parametrize("bad", ["", "password", KEY.rstrip("="), KEY[:-2]+"9=", KEY+"\n"])
def test_invalid_config_and_custom_override(monkeypatch, bad):
    monkeypatch.setenv("TEAQL_SECURE_DOC_REF_KEY", bad)
    with pytest.raises(ObjectReferenceError, match="REFERENCE_CONFIGURATION"):
        ObjectReferenceRuntimeBuilder().enable_default().build()
    class Extended(ObjectIdentity):
        extra = "opaque"
    class Codec:
        def protect(self, request, name, value):
            assert value is extended and request is ctx
            return "opaque"
        def restore(self, request, token, name):
            return extended
    extended, codec = Extended(3, -2), Codec()
    for builder in [ObjectReferenceRuntimeBuilder().with_codec(codec).enable_default(),
                    ObjectReferenceRuntimeBuilder().enable_default().with_codec(codec)]:
        app = builder.build()
        ctx = app.bind_context(UserContext())
        assert ctx.object_reference_codec is app.new_context().object_reference_codec
        assert ctx.protect_object_reference("item", extended) == "opaque"
        assert ctx.restore_object_reference("opaque", "item") is extended


def test_collection_and_graph(context, caplog):
    adapter = ObjectReferenceJSON(context)
    ordinary = {"id": "unprotected", "_secureDocRef": "business"}
    value = Item(id=41, version=-2, data=ordinary, parent=42, children=[
        Item(id=42, quantity=5), Item(id=43, version=0, parent=None, children=[])])
    value.children.append(Item(id=44, version=7, quantity=1))
    value.children[-1]._creation_state = EntityCreationState.RESERVED
    mapped = json.loads(adapter.dumps(Item, [value], many=True))[0]
    assert mapped["data"] == ordinary and mapped["parent"] == {}
    assert mapped["children"][0] == {"quantity":5} and mapped["children"][2] == {"quantity":1}
    assert mapped["children"][1]["children"] == [] and mapped["children"][1]["parent"] is None
    assert context.restore_object_reference(mapped["_secureDocRef"], "order_item") == ObjectIdentity(41, -2)
    assert context.restore_object_reference(mapped["children"][1]["_secureDocRef"], "order_item") == ObjectIdentity(43, 0)
    assert "/0/parent" in caplog.text and "tsr1." not in caplog.text and "42" not in caplog.text
    with pytest.raises(EntityJSONError) as rejected:
        adapter.loads(Item, json.dumps([mapped]), many=True)
    assert rejected.value.code == "REFERENCE_REQUIRED" and rejected.value.location.instance_path == "/0/parent"
    restored = ObjectReferenceJSON(context, lambda loc: InputMode.EITHER).loads(Item, json.dumps([mapped]), many=True)[0]
    assert restored.version == -2 and restored.parent._loaded_fields == set()
    assert restored.children[1]._loaded_fields == {"id", "version", "parent", "children"}
    assert value.children[0].id == 42 and value.parent == 42


@pytest.mark.parametrize(("payload","code"), [
    ('{"objectId":null}', "REFERENCE_RAW_IDENTITY"),
    ('{"version":null,"_secureDocRef":"unused"}', "REFERENCE_RAW_IDENTITY"),
    ('{"objectId":0,"object_id":3}', "REFERENCE_DUPLICATE_MEMBER"),
    ('{"version":1,"version":2}', "REFERENCE_DUPLICATE_MEMBER"),
    ('{"_secureDocRef":null,"_secureDocRef":null}', "REFERENCE_DUPLICATE_MEMBER"),
    ('{"_secureDocRef":null}', "REFERENCE_INVALID"), ('{"_secureDocRef":""}', "REFERENCE_INVALID"),
    ('{"_secureDocRef":false}', "REFERENCE_INVALID"), ('{"_secureDocRef":"forged"}', "REFERENCE_INVALID"),
    ('{"isNew":true}', "REFERENCE_REQUIRED"),
])
def test_identity_combinations_before_binding(context, payload, code):
    with pytest.raises(EntityJSONError) as rejected:
        ObjectReferenceJSON(context).loads(Item, payload)
    assert rejected.value.code == code and "forged" not in str(rejected.value)


def test_scoped_policy_collisions_and_plain_calls(context):
    root = ObjectLocation().property("envelope_item")
    existing = ObjectReferenceJSON(context)
    payload = json.loads(existing.dumps(Item, Item(id=2, version=-8)))
    payload["quantity"] = 5
    got = existing.loads(Item, json.dumps(payload), location=root)
    assert (got.id, got.version, got.quantity) == (2, -8, 5)
    with pytest.raises(EntityJSONError) as bad:
        existing.loads(Item, "[{}]", many=True, location=root, profile="snake_case")
    assert bad.value.instance_path == "/envelope_item/0"
    with pytest.raises(EntityJSONError) as bad:
        ObjectReferenceJSON(context, InputMode.CREATE).loads(Item, json.dumps(payload))
    assert bad.value.code == "REFERENCE_INPUT_MODE"
    payload["parent"] = "9"
    with pytest.raises(EntityJSONError) as bad:
        existing.loads(Item, json.dumps(payload), location=root)
    assert bad.value.code == "REFERENCE_RAW_IDENTITY" and bad.value.instance_path == "/envelopeItem/parent"
    assert ObjectReferenceJSON(context, InputMode.CREATE).loads(Item, "{}")._loaded_fields == set()
    with pytest.raises(EntityJSONError) as bad:
        ObjectReferenceJSON(UserContext(), InputMode.EITHER).loads(Item, "[]", many=True)
    assert bad.value.code == "REFERENCE_UNAVAILABLE"
    class Collision(Item):
        _teaql_json_schema = EntityJSONSchema("Mixed", (Field("_secureDocRef","unused","text"),))
    with pytest.raises(EntityJSONError) as bad:
        existing.dumps(Collision, [], many=True)
    assert bad.value.code == "REFERENCE_FIELD_COLLISION"
    with pytest.raises(EntityJSONError) as bad:
        ObjectReferenceJSON(context, schemas=[Collision._teaql_json_schema])
    assert bad.value.code == "REFERENCE_FIELD_COLLISION"
    projected = Item(id=1, version=2)
    projected._projection_properties = ProjectionProperties({"_secureDocRef": "no"}, []).with_selected_aliases(["_secureDocRef"])
    with pytest.raises(EntityJSONError) as bad:
        existing.dumps(Item, projected)
    assert bad.value.code == "REFERENCE_FIELD_COLLISION"
    assert json.loads(Item._teaql_json_schema.dumps(Item(id=3, version=-1))) == {"objectId":"3","version":"-1"}


def test_original_ksml_override(context):
    class Explicit(Item):
        _teaql_json_schema = EntityJSONSchema("XMLForeign", Item._teaql_json_schema.fields, ksml_type="xml.Foreign")
    ref = json.loads(ObjectReferenceJSON(context).dumps(Explicit, Explicit(id=1, version=3)))["_secureDocRef"]
    assert context.restore_object_reference(ref, "xml.Foreign") == ObjectIdentity(1, 3)


def test_real_generated_model_hydration_and_reserved_creation(context, monkeypatch):
    root = Path(__file__).resolve().parents[3]
    monkeypatch.syspath_prepend(str(root / "examples/business-id/python-lib-core"))
    from models.purchase_order import PurchaseOrder
    from models.platform import Platform
    adapter = ObjectReferenceJSON(context)
    parent = Platform._teaql_from_record(id=30, version=-2, purchase_order_list=[
        PurchaseOrder._teaql_from_record(id=9, version=2, supplier="A")])
    wire = adapter.dumps(Platform, parent)
    loaded = adapter.loads(Platform, wire)
    assert isinstance(loaded, Platform) and loaded.id == 30
    assert loaded._purchase_order_list[0].supplier == "A" and loaded._purchase_order_list[0].id == 9
    assert loaded._creation_state is EntityCreationState.HYDRATED
    new = PurchaseOrder._teaql_from_reserved_id(789)
    new.version = 0
    new._loaded_fields.add("version")
    assert json.loads(adapter.dumps(PurchaseOrder, new)) == {}

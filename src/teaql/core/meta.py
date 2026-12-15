class PropertyDescriptor:
    def __init__(self, name: str, property_type: str = "String"):
        self.name = name
        self.property_type = property_type
        self.column_name_val = name
        self._is_id = False
        self._is_version = False
        self._is_int32 = False
        self.nullable = True
        self.generated_on_insert = False
        self.generated_on_update = False
        self.create_function = None
        self.update_function = None
        self.log_policy_val = 'unknown'
    def log_policy(self, policy):
        """Trusted schema policy; incoming requests cannot override it."""
        if policy not in ('plain', 'masked', 'credential', 'unknown'):
            raise ValueError('invalid SQL parameter log policy')
        self.log_policy_val = policy
        return self
    def column_name(self, name): 
        self.column_name_val = name
        return self
    def is_id(self): 
        self._is_id = True
        return self
    def is_version(self): 
        self._is_version = True
        return self
    def integer32(self):
        """Model Integer uses the shared I64 carrier but a signed 32-bit domain."""
        self._is_int32 = True
        return self
    def required(self):
        self.nullable = False
        return self

    def fixed_by_runtime(self, *, insert=False, update=False):
        """Trusted generated metadata, not a caller-supplied validation bypass."""
        self.generated_on_insert = insert
        self.generated_on_update = update
        return self

    def on_create_from_context(self, function):
        self.create_function = function
        self.generated_on_insert = True
        return self

    def on_update_from_context(self, function):
        self.update_function = function
        self.generated_on_update = True
        return self

class RelationDescriptor:
    def __init__(self, name: str, target_entity: str):
        self.name = name
        self.target_entity = target_entity
        self.local_key = "id"
        self.foreign_key = ""
        self.is_many = False

    def local(self, field_name: str):
        self.local_key = field_name
        return self

    def foreign(self, field_name: str):
        self.foreign_key = field_name
        return self

    def many(self):
        self.is_many = True
        return self

class EntityDescriptor:
    def __init__(self, name: str):
        self._name = name
        self.table_name_val = name
        self.properties = []
        self.relations = []
        self.audit_mask_fields_val = []
        self.audit_mask_fields_declared = False
        self.audit_value_max_len_val = None
    def table_name(self, name): 
        self.table_name_val = name
        return self
    def property(self, prop): 
        self.properties.append(prop)
        return self

    def relation(self, relation):
        self.relations.append(relation)
        return self

    def relation_by_name(self, name):
        return next((relation for relation in self.relations if relation.name == name), None)

    def property_by_name(self, name):
        return next((prop for prop in self.properties if prop.name == name), None)

    def audit_mask_fields(self, fields):
        def resolve_audit_mask_fields_val():
            if fields is not None:
                return list(fields)
            return []

        self.audit_mask_fields_val = resolve_audit_mask_fields_val()
        self.audit_mask_fields_declared = fields is not None
        return self

    def audit_value_max_len(self, max_len):
        if max_len is not None and max_len < 0:
            raise ValueError("audit value max length cannot be negative")
        self.audit_value_max_len_val = max_len
        return self

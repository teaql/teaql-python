# Edit an order line

The console app opens an order line with a quantity of two. It changes the quantity in the client form, submits the original `_secureDocRef`, then displays the saved order line. The application checks the restored ID and version before updating its in-memory record and issuing a reference for the next edit.

From this repository, install the Python runtime and its object-reference package in a virtual environment once.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install . ./packages/teaql-object-reference
./examples/order-line-editor/run.sh
```

The default changes the quantity to five. Supply a positive 32-bit integer to try a different edit.

```sh
./examples/order-line-editor/run.sh 9
```

Compare the references on the three output lines. The submitted form carries the reference from the loaded row. The saved row has a new reference for version four. Each launch starts with a fresh row and uses a process-local random key unless `TEAQL_SECURE_DOC_REF_KEY` is set. The example uses the checkout’s generated standard-order `OrderItem`.

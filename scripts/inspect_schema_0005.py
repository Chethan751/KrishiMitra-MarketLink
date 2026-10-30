import sys
sys.path.insert(0, ".")
from backend.app.db.session import get_engine
from sqlalchemy import inspect

engine = get_engine()
insp = inspect(engine)

print("=== TABLE: market_arrivals ===")
print("Columns:")
for col in insp.get_columns("market_arrivals"):
    print(f"  {col['name']}: {col['type']}, nullable={col['nullable']}, default={col['default']}")

print("\nUnique Constraints:")
for uc in insp.get_unique_constraints("market_arrivals"):
    print(f"  {uc['name']}: {uc['column_names']}")

print("\nCheck Constraints:")
for ck in insp.get_check_constraints("market_arrivals"):
    print(f"  {ck['name']}: {ck['sqltext']}")

print("\nIndexes:")
for ix in insp.get_indexes("market_arrivals"):
    print(f"  {ix['name']}: {ix['column_names']}, unique={ix['unique']}, dialect_options={ix.get('dialect_options')}")

print("\n=== TIMESTAMPS COMPARISON ===")
for col in insp.get_columns('market_prices'):
    if 'timestamp' in col['name'] or 'retrieved' in col['name']:
        print('market_prices:', col['name'], col['type'], type(col['type']))

for col in insp.get_columns('market_arrivals'):
    if 'timestamp' in col['name'] or 'retrieved' in col['name']:
        print('market_arrivals:', col['name'], col['type'], type(col['type']))
cols_0005 = {
    'arrival_change_percentage', 'demand_signal', 'data_sufficiency_status',
    'confidence_level', 'sample_size', 'source_record_ids', 'inferred_signal_rationale'
}
for col in insp.get_columns("demand_trends"):
    if col['name'] in cols_0005:
        print(f"  {col['name']}: {col['type']}, nullable={col['nullable']}, default={col['default']}")

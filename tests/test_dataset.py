import json
from pathlib import Path
def test_dataset_has_expected_collections_and_orders():
    d=json.loads((Path(__file__).resolve().parents[1]/"data"/"food_users.json").read_text())
    assert set(d)=={"data_as_of","users","accounts","plans","orders","delivery_events"}
    assert len(d["users"])>=3

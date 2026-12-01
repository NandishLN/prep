import json
from pathlib import Path
def test_dataset_has_three_collections():
    d=json.loads((Path(__file__).resolve().parents[1]/"data"/"food_users.json").read_text())
    assert set(d)=={"users","accounts","plans"}
    assert len(d["users"])>=3

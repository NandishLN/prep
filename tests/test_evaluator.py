def evaluate(required,forbidden,actual):
    required,forbidden,actual=set(required),set(forbidden),set(actual)
    missing=required-actual
    unwanted=forbidden&actual
    return {"missing":sorted(missing),"unwanted":sorted(unwanted),"passed":not missing and not unwanted}

def test_tool_selection_pass():
    assert evaluate({"get_user_details"},{"get_user_plan"},["get_user_details"])["passed"]

def test_missing_tool_fails():
    r=evaluate({"get_user_details","get_user_plan"},set(),["get_user_details"])
    assert r["missing"]==["get_user_plan"] and not r["passed"]

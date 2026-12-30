def snapshot(tree):
    selected = tree.get_selected_node()
    expanded = [n.id for n in tree.model.nodes.values() if n.expanded]
    if tree.query:
        expanded, selected = tree.before
    return {"version": 1, "expanded": list(expanded),
            "checked": tree.get_checked_ids(), "selected": selected.id if selected else None}


def validate(state):
    if not isinstance(state, dict) or state.get("version") != 1:
        raise ValueError("Versión de estado no válida")
    for key in ("checked", "expanded"):
        if not isinstance(state.get(key), list) or not all(isinstance(i, str) for i in state[key]):
            raise ValueError(key)
    if state.get("selected") is not None and not isinstance(state["selected"], str):
        raise ValueError("selected")

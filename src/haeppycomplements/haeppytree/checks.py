def recalculate(nodes):
    for node in reversed(list(nodes)):
        if node.branch:
            node.total = sum(child.total for child in node.children)
            node.marked = sum(child.marked for child in node.children)
            node.checked = bool(node.total and node.total == node.marked)
        else:
            node.total = int(node.checkable)
            node.marked = int(node.checkable and node.checked)


def cascade(node, value):
    stack = [node]
    while stack:
        item = stack.pop()
        if not item.enabled or not item.checkable:
            continue
        if item.branch:
            stack.extend(item.children)
        else:
            item.checked = value

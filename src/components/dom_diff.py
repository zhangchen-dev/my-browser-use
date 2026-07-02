def compute_diff(before: dict, after: dict) -> list[dict]:
    """比较两次 DOM 快照，返回最小补丁列表。

    每个补丁只包含发生变化的字段：classList / attrs / innerHTML。
    """
    patches: list[dict] = []
    all_ids = set(before) | set(after)

    for node_id in sorted(all_ids, key=lambda x: int(x) if x.isdigit() else x):
        prev = before.get(node_id)
        curr = after.get(node_id)
        if prev is None or curr is None:
            continue

        patch: dict = {'id': node_id}
        changed = False

        if prev.get('classList') != curr.get('classList'):
            patch['classList'] = curr.get('classList', [])
            changed = True

        prev_attrs = prev.get('attrs') or {}
        curr_attrs = curr.get('attrs') or {}
        attr_changes = {}
        for key in set(prev_attrs) | set(curr_attrs):
            if prev_attrs.get(key) != curr_attrs.get(key):
                attr_changes[key] = curr_attrs.get(key, '')
        if attr_changes:
            patch['attrs'] = attr_changes
            changed = True

        if prev.get('innerHTML') != curr.get('innerHTML'):
            patch['innerHTML'] = curr.get('innerHTML', '')
            changed = True

        if changed:
            patches.append(patch)

    return patches


def has_visible_changes(patches: list[dict]) -> bool:
    """判断补丁列表是否包含实际可见的变更。"""
    if not patches:
        return False
    for patch in patches:
        if patch.get('classList') or patch.get('attrs') or patch.get('innerHTML'):
            return True
    return False
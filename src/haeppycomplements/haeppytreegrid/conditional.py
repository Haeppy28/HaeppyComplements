from dataclasses import replace
from ..powergrid.core.conditional_engine import ConditionalEngine


class Conditional:
    def _init_rules(self):
        self._conditional = ConditionalEngine(self._index, self._rule_error)

    def _rule_error(self, name, row, message):
        self.ruleEvaluationError.emit(row, name, message)

    def _rule_args(self, node, col):
        model = self.model
        if node.branch:
            return model.values, node, col, model.totals.get(node, {})
        return model.rule_values, model.positions[node], col, None

    def matched_rules(self, id, column):
        return list(self._conditional.matching(*self._rule_args(self.model.nodes[id], self._index[column])))

    def get_rules(self):
        return list(self._conditional.rules.values())

    def get_rule(self, name):
        return self._conditional.rules[name]

    def set_rules(self, rules):
        previous = self._conditional.rules
        self._conditional.install(rules)
        self.refresh_rules()
        for name, rule in self._conditional.rules.items():
            if name in previous and previous[name].enabled != rule.enabled:
                self.ruleEnabledChanged.emit(name, rule.enabled)
        self.rulesChanged.emit()

    def add_rule(self, rule):
        self.set_rules([*self.get_rules(), rule])

    def remove_rule(self, name):
        self.get_rule(name)
        self.set_rules(r for r in self.get_rules() if r.name != name)

    def update_rule(self, name, **changes):
        updated = replace(self.get_rule(name), **changes)
        self.set_rules(updated if r.name == name else r for r in self.get_rules())

    def enable_rule(self, name):
        self.update_rule(name, enabled=True)

    def disable_rule(self, name):
        self.update_rule(name, enabled=False)

    def clear_rules(self):
        self.set_rules(())

    def refresh_rules(self):
        if self._frozen_view is not None:
            self._frozen_view.viewport().update()
        self.view.viewport().update()

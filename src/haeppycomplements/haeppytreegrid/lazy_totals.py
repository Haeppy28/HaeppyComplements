class ProviderTotals:
    def set_provider_totals(self, totals, parent_id=None):
        self._provider_totals[parent_id] = dict(totals)
        self.providerTotalsChanged.emit(parent_id)
        self._refresh()

    def provider_totals(self,parent_id=None):
        return dict(self._provider_totals.get(parent_id,{}))

    def _store_totals(self,key,result):
        updates = {}
        if result.aggregates:
            updates[key] = result.aggregates
        if "totals" in result.metadata:
            updates[None] = result.metadata["totals"]
        for parent,values in updates.items():
            self._provider_totals[parent] = dict(values)
            self.providerTotalsChanged.emit(parent)

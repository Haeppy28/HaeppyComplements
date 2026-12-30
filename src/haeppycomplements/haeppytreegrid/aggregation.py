from ..powergrid.features.summaries import allowed_ops, raw_summary


def check_operation(column, op):
    if op is not None and op not in allowed_ops(column.type):
        raise ValueError(f"Operación no válida para {column.key}: {op}")


class Aggregation:
    def set_aggregation(self, key, op):
        if key == self.tree_column:
            raise ValueError("La columna jerárquica contiene el nombre del nodo")
        column = self.column_def(key)
        if not callable(op):
            check_operation(column,op)
        if op is None:
            self._aggregations.pop(key,None)
        else:
            self._aggregations[key] = op
        self._refresh()

    def aggregation_value(self, node_id, key):
        return self.model.cell(self.model.nodes[node_id],self._index[key])

    def _consolidate(self, rows):
        m = self.model
        buckets = {n:[] for n in m.nodes.values() if n.branch}
        for row in rows:
            parent = m.parents[m.records[row]]
            while parent:
                buckets[parent].append(row)
                parent = m.parents[parent]
        dirty = getattr(m,"dirty_branches",None)
        m.dirty_branches = None
        previous = m.totals
        m.totals = {}
        records = []
        for node,indices in buckets.items():
            if dirty is not None and node not in dirty and node in previous:
                m.totals[node] = previous[node]
                records.append(previous[node])
                continue
            record = m.record(node)
            for key,op in self._aggregations.items():
                col = self._index[key]
                try:
                    if callable(op):
                        record[key] = op([m.records[i] for i in indices])
                    else:
                        record[key] = raw_summary(op,self._columns[col],m.values.cache(col),indices)
                except Exception as error:
                    record[key] = None
                    self.aggregationError.emit(node,key,str(error))
            if self._scope.value=="provider":
                for key in self._aggregations:
                    record[key] = self._provider_totals.get(node.id,{}).get(key)
            m.totals[node] = record
            records.append(record)
        m.branch_rows = {n:i for i,n in enumerate(buckets)}
        m.branches.set_rows(records)

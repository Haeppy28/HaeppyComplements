from .styles import FROZEN_DIVIDER
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QAbstractItemView
from ..haeppytree.delegate import TreeView


class Frozen(TreeView):
    def startDrag(self, actions):
        if self.tree.movement_available():
            super().startDrag(actions)

    def paint_band_divider(self,p,height):
        p.fillRect(self.width()-2,0,2,height,QColor(FROZEN_DIVIDER))

    def scrollTo(self,index,hint=QAbstractItemView.EnsureVisible):
        if index.column() in self.tree.pinned:
            super().scrollTo(index,hint)

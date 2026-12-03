from shalav import *


class Figure(ShalavScene):
    def construct(self):
        title = HText("D flip-flop: Q מתעדכן בעליית שעון", size=36).to_edge(UP)
        td = timing_diagram({"D": "0110.0", "Q": "x011.0"}, clock=True, cell=0.9)
        td.scale(1.3)
        safe_frame(td)
        self.add(title, td)

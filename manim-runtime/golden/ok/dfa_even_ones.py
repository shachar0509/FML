from shalav import *


class Figure(ShalavScene):
    def construct(self):
        title = HText("אוטומט: מספר זוגי של אחדות", size=36).to_edge(UP)
        dfa = automaton(
            states=["q_0", "q_1"], start="q_0", accepting=["q_0"],
            transitions={("q_0", "q_1"): "1", ("q_1", "q_0"): "1",
                         ("q_0", "q_0"): "0", ("q_1", "q_1"): "0"},
        ).shift(DOWN * 0.2)
        safe_frame(dfa)
        self.add(title, dfa)

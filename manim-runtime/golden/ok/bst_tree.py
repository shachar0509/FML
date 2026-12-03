from shalav import *


class Figure(ShalavScene):
    def construct(self):
        title = HText("עץ חיפוש בינארי", size=40).to_edge(UP)
        t = tree([(8, 3), (8, 10), (3, 1), (3, 6), (10, 14)], root=8).shift(DOWN * 0.5)
        safe_frame(t)
        self.play(Write(title))
        self.play(FadeIn(t[1]), Create(t[0]))
        self.wait(2)

from shalav import *


class Figure(ShalavScene):
    def construct(self):
        title = HText("שיפוע המשיק = הנגזרת", size=40).to_edge(UP)
        axes = Axes(x_range=[-1, 3, 1], y_range=[-1, 5, 1], x_length=7, y_length=5,
                    tips=False, axis_config={"color": MUTED}).shift(DOWN * 0.4 + LEFT * 1.5)
        labels = axes.get_axis_labels(MathTex("x"), MathTex("y"))
        graph = axes.plot(lambda x: 0.5 * x ** 2, x_range=[-1, 3], color=PRIMARY)
        f_label = math_label(r"f(x)=\tfrac12 x^2", color=PRIMARY).next_to(axes, RIGHT, buff=0.3).shift(UP * 1.5)

        self.play(Write(title))
        self.play(Create(axes), Write(labels))
        self.play(Create(graph), Write(f_label))
        self.wait(1)

        t = ValueTracker(0.5)

        def tangent():
            x0 = t.get_value()
            slope = x0
            p = axes.c2p(x0, 0.5 * x0 ** 2)
            d = axes.c2p(x0 + 1, 0.5 * x0 ** 2 + slope) - p
            d = d / np.linalg.norm(d)
            return Line(p - 2 * d, p + 2 * d, color=ACCENT, stroke_width=4)

        line = always_redraw(tangent)
        dot = always_redraw(lambda: Dot(axes.c2p(t.get_value(), 0.5 * t.get_value() ** 2), color=HIGHLIGHT))
        readout = always_redraw(lambda: math_label(
            r"f'(x_0) = " + f"{t.get_value():.2f}", color=ACCENT).next_to(f_label, DOWN, buff=0.4))

        self.play(Create(line), FadeIn(dot), Write(readout))
        self.wait(1)
        self.play(t.animate.set_value(2.5), run_time=4)
        self.wait(1)
        self.play(t.animate.set_value(-0.5), run_time=3)
        self.wait(2)

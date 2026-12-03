from shalav import *


class Figure(ShalavScene):
    def construct(self):
        title = HText("מעגל RC טורי", size=40).to_edge(UP)
        src = voltage_source(label="V_s").rotate(PI / 2).move_to(LEFT * 3)
        r = resistor(label="R").move_to(UP * 1.5)
        c = capacitor(label="C").rotate(PI / 2).move_to(RIGHT * 3)
        c_label_fix = c[-1].rotate(-PI / 2).next_to(c, RIGHT, buff=0.2)
        s_top, s_bot = src.get_terminals()[1], src.get_terminals()[0]
        r_l, r_r = r.get_terminals()
        c_top, c_bot = c.get_terminals()[1], c.get_terminals()[0]
        src[-1].rotate(-PI / 2).next_to(src, LEFT, buff=0.2)
        wires = VGroup(
            wire(s_top, r_l, [s_top[0], r_l[1], 0]),
            wire(r_r, c_top, [c_top[0], r_r[1], 0]),
            wire(c_bot, s_bot, [c_bot[0], -1.5, 0], [s_bot[0], -1.5, 0]),
        )
        gnd = ground().next_to([0, -1.5, 0], DOWN, buff=0)
        current = safe_arrow(LEFT * 1.0 + UP * 2.1, RIGHT * 1.0 + UP * 2.1, color=PRIMARY)
        i_label = math_label("i(t)", color=PRIMARY).next_to(current, UP, buff=0.1)
        group = VGroup(src, r, c, wires, gnd, node_dot([0, -1.5, 0]), current, i_label)
        safe_frame(VGroup(title, group))
        self.add(title, group)

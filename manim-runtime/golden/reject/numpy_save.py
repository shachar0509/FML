from shalav import *
class Figure(ShalavScene):
    def construct(self):
        np.savetxt("x.txt", np.zeros(3))

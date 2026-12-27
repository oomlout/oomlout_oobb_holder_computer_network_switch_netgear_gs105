"""Arrange this project in millimetres. The studio supplies the Blender primitives."""
PART = ROOT / "parts" / "oobb_holder_computer_network_switch_netgear_gs105_101_mm_port_face_9_width_7_height_36_mm_depth"


def arrange(**kwargs):
    bench(299,pad=False)
    for key in ("base","front","rear","switch"):
        shade="black" if key=="base" else "teal" if key in ("front","rear","power","usb") else "dark"
        mesh(ROOT/"build/showcase"/(key+".stl"),shade)
    for i in range(1,5):
        mesh(ROOT/"build/showcase"/f"screw_{i}.stl","black")
        mesh(ROOT/"build/showcase"/f"nut_{i}.stl","steel")
    for x,c in ((-29,"blue"),(0,"white"),(14.5,"wire")):
        y,z=-47,18
        box("Plug boot",c,(x,y-7,z),(11.6,17,9),1)
        cable("Patch cable",c,[(x,y-15,z),(x,y-27,z),(x+9,y-58,4),(x-18,y-209,3)],2.8)
    camera(274,(0,-7,12),(.73,-1.65,.98))

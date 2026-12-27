// Dimensions in millimetres. Origin at the centre of the underside.
$fn = 50;
w = 119;
h = 104;
r = 5;
b = 4.5;
z = 35;
strap = 14;
rail_y = [-22.5, 22.5];
gap = 27.75;
opening = 94.25;
x = 52.5;
mount_y = 37.5;
aux_y = [-45, -30, -15, 0, 15, 30, 45];
small_y = [-7.5, 7.5];
foot_x = 35;
foot_y = [-34.5, 30.5];
foot_r = 5;
foot_depth = 1.5;
stop_x = 0;
stop_w = 0;
stop_h = 0;
stop_d = 0;
stop_gap = 0;
bolt = 25;
nut = 2.5;
hex_r = 3.462;
bore = 1.8;
head = 3;
layer = 0.3;

module blank(width, height, depth) {
    hull()
        for (i=[-1,1], j=[-1,1])
            translate([i*(width/2-r),j*(height/2-r),0]) cylinder(h=depth,r=r);
}

// The same two closing cuts as the original OOBB socket and nut pockets.
module bridge() {
    translate([-1.75,-3.25,0]) cube([3.5,6.5,layer]);
    translate([-1.75,-1.75,layer]) cube([3.5,3.5,layer]);
}

module base() {
    difference() {
        union() {
            blank(w,h,b);
            if (stop_h > 0)
                for (i=[-stop_x,stop_x],j=[-1,1])
                    translate([i,j*(stop_gap+stop_d)/2,b+stop_h/2])
                        cube([stop_w,stop_d,stop_h],center=true);
        }
        if (foot_depth > 0)
            for (i=[-foot_x,foot_x],j=foot_y)
                translate([i,j,b-foot_depth]) cylinder(h=foot_depth,r=foot_r);
        for (i=[-x,x]) {
            for (j=[-mount_y,mount_y]) translate([i,j,0]) {
                cylinder(h=b,r=2.125);
                translate([0,0,b-3]) cylinder(h=3,r1=2.125,r2=3.75);
            }
            for (j=small_y) translate([i,j,0]) cylinder(h=b,r=bore);
            for (j=aux_y) translate([i,j,0]) cylinder(h=b,r=3.25);
            for (j=rail_y) translate([i,j,0]) {
                cylinder(h=b,r=bore);
                cylinder(h=nut,r=hex_r,$fn=6);
                translate([0,0,nut]) bridge();
            }
        }
    }
}

module rail() {
    difference() {
        translate([0,0,b]) blank(w,strap,z-b);
        translate([-opening/2,-strap,0]) cube([opening,2*strap,b+gap]);
        for (i=[-x,x]) translate([i,0,0]) {
            cylinder(h=z,r=bore);
            translate([0,0,bolt]) cylinder(h=z-bolt,r=head);
            translate([0,0,bolt]) mirror([0,0,1]) bridge();
        }
    }
}

module print_rail() {
    translate([0,0,z]) rotate([180,0,0]) rail();
}
base();
translate([0,-69,0]) print_rail();
translate([0,69,0]) print_rail();

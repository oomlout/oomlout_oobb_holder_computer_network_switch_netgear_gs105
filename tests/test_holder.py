"""Measure the finished meshes independently of the generation functions."""
import unittest
import numpy as np
import trimesh
from catalogue import records


def centres(mesh, height, diameter):
    section = mesh.section([0,0,1],[0,0,height])
    return sorted(tuple(np.round((p.min(axis=0)+p.max(axis=0))[:2]/2,2))
                  for p in section.discrete if np.isclose(np.ptp(p[:,0]),diameter,atol=.001))


class SwitchHolderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.modern,cls.legacy = records()

    def test_envelopes(self):
        for (folder,item),case,gap,thickness in [(self.modern,[101,94,27],101.5,3.75),
                                                 (self.legacy,[94,101,27],94.25,2.75)]:
            self.assertEqual(item["oobb_details"]["device_mm"],case)
            self.assertEqual(item["oobb_details"]["port_count"],5)
            rail = trimesh.load_mesh(folder/"part_2/3dpr.stl")
            h = rail.bounds[1,2]
            roof = rail.ray.intersects_location([[0,0,h]],[[0,0,-1]])[0]
            side = rail.ray.intersects_location([[0,0,h-2]],[[1,0,0]])[0]
            self.assertAlmostEqual(h-roof[:,2].max(),27.75,places=3)
            self.assertAlmostEqual(2*side[:,0].min(),gap,places=3)
            self.assertAlmostEqual(roof[:,2].max(),thickness,places=3)
            self.assertGreater(gap,case[0])

    def test_mating_holes(self):
        for (folder,item),x0 in [(self.modern,60),(self.legacy,52.5)]:
            plate = trimesh.load_mesh(folder/"part_1/3dpr.stl")
            rail = trimesh.load_mesh(folder/"part_2/3dpr.stl")
            def expected(rows):
                return [(x,y) for x in (-x0,x0) for y in rows]
            self.assertEqual(centres(plate,.9,4.25),expected([-37.5,37.5]))
            self.assertEqual(centres(plate,.9,6.924),expected([-22.5,22.5]))
            self.assertEqual(centres(plate,.9,6.5),expected(range(-45,46,15)))
            self.assertEqual(centres(plate,.9,3.6),expected([-7.5,7.5]))
            self.assertEqual(centres(rail,1,6),expected([0]))

    def test_legacy_recesses(self):
        base = trimesh.load_mesh(self.legacy[0]/"part_1/3dpr.stl")
        locations = [(x,y) for x in (-35,35) for y in (-34.5,30.5)]
        self.assertEqual(centres(base,4,10),locations)
        for x,y in locations:
            floor = base.ray.intersects_location([[x,y,6]],[[0,0,-1]])[0]
            self.assertAlmostEqual(floor[:,2].max(),3,places=4)

    def test_v5_stops(self):
        base = trimesh.load_mesh(self.modern[0]/"part_1/3dpr.stl")
        self.assertEqual(centres(base,5,12),[(x,y) for x in (-41,41) for y in (-49.25,49.25)])
        for x in (-41,41):
            for sign in (-1,1):
                hit = base.ray.intersects_location([[x,0,5]],[[0,sign,0]])[0]
                self.assertAlmostEqual(abs(hit[:,1]).min(),47.5,places=4)
        self.assertAlmostEqual(base.bounds[1,2],6.5,places=4)

    def test_bed_layout(self):
        for folder,_ in (self.modern,self.legacy):
            pieces = trimesh.load_mesh(folder/"3dpr.stl").split()
            self.assertEqual(len(pieces),3)
            ranges = []
            for mesh in pieces:
                self.assertTrue(mesh.is_volume)
                self.assertAlmostEqual(mesh.bounds[0,2],0,places=5)
                ranges.append(mesh.bounds[:,1])
            ranges.sort(key=lambda pair:pair[0])
            for before,after in zip(ranges,ranges[1:]):
                self.assertGreaterEqual(after[0]-before[1],9.99)
            self.assertEqual((folder/"part_2/3dpr.scad").read_bytes(),(folder/"part_3/3dpr.scad").read_bytes())


if __name__=="__main__":
    unittest.main()

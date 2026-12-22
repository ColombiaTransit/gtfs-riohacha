import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parents[1]/"scripts"))
from trace_official_routes import Network,edge_names,trace

P=lambda lat,lon:{"lat":11.5+lat/1000,"lon":-72.9+lon/1000}
def way(i,name,nodes,points,**tags):
    return dict(type="way",id=i,nodes=nodes,geometry=[P(*p) for p in points],tags=dict(name=name,highway="residential",**tags))

class TraceTests(unittest.TestCase):
    def setUp(self):
        # Square 1-2-3-4 with a shorter diagonal 1-3 that is not on the map.
        self.ways=[
            way(1,"Avenida Calle 1",[1,2],[(0,0),(0,4)]),
            way(2,"Carrera 2",[2,3],[(0,4),(4,4)]),
            way(3,"Calle 3",[3,4],[(4,4),(4,0)]),
            way(4,"Carrera 4",[4,1],[(4,0),(0,0)],oneway="yes"),
            way(5,"Diagonal",[1,3],[(0,0),(4,4)]),
        ]
        self.route=dict(legs=[
            {"on":["Calle 1"],"to":["Calle 1","Carrera 2"]},
            {"on":["Carrera 2"],"to":["Carrera 2","Calle 3"]},
            {"on":["Calle 3"],"to":["Calle 3","Carrera 4"]},
            {"on":["Carrera 4"],"to":"terminal"}])
    def test_follows_named_streets(self):
        net=Network(self.ways);path=trace(net,self.route,[1])
        self.assertEqual(path,[1,2,3,4,1])
        self.assertEqual(edge_names(net,path),["Calle 1","Carrera 2","Calle 3","Carrera 4"])
    def test_respects_oneway(self):
        self.ways[3]["tags"]["oneway"]="-1"
        with self.assertRaises(ValueError):trace(Network(self.ways),self.route,[1])  # no legal way out of node 4
    def test_unknown_crossing_fails(self):
        self.route["legs"][0]["to"]=["Calle 1","Carrera 99"]
        with self.assertRaises(ValueError):trace(Network(self.ways),self.route,[1])

if __name__=="__main__":unittest.main()

import csv, io, tempfile, unittest, zipfile
from datetime import date
from pathlib import Path
from scripts.build_gtfs import build

def fixture():
    visits=[dict(stop_id="test1",name="TEST 1",lon=-72.91,lat=11.54,shape_index=0,arrival_secs=0,departure_secs=0,source="synthetic"),
            dict(stop_id="test2",name="TEST 2",lon=-72.909,lat=11.541,shape_index=1,arrival_secs=120,departure_secs=120,source="synthetic")]
    windows={s:[dict(start="06:00:00",end="18:00:00" if s=="sun_holiday" else "20:00:00",headway_secs=600)] for s in ("mon_sat","sun_holiday")}
    return dict(status="synthetic_test",agency=dict(name="SYNTHETIC TEST",url="https://example.org"),fare_cop=3000,routes=[dict(id="TEST",name="TEST ONLY",source="synthetic",schedule_source="synthetic",stops_source="synthetic",coordinates=[[-72.91,11.54],[-72.909,11.541]],visits=visits,service=windows)])

class BuildTest(unittest.TestCase):
    def test_calendar_and_tables(self):
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)/"test.zip"
            build(fixture(),out,date(2026,12,13),True)
            with zipfile.ZipFile(out) as z:
                def rows(name):return list(csv.DictReader(io.StringIO(z.read(name+".txt").decode())))
                days=rows("calendar_dates")
                self.assertEqual(len(days),90)
                self.assertEqual(len({r["date"] for r in days}),90)
                for day in ("20261213","20261225","20270101","20270111"):
                    self.assertEqual(next(r["service_id"] for r in days if r["date"]==day),"sun_holiday")
                self.assertEqual(len(rows("trips")),2)
                self.assertEqual(len(rows("stop_times")),4)
                self.assertEqual(len(rows("frequencies")),2)
                self.assertEqual(rows("feed_info")[0]["feed_end_date"],"20270312")
    def test_reject_unreviewed(self):
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)/"test.zip"
            with self.assertRaises(ValueError):build(fixture(),out,date(2026,12,13))
            self.assertFalse(out.exists())
    def test_reject_wrong_stop_order(self):
        data=fixture()
        data["routes"][0]["visits"][1]["shape_index"]=0
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):build(data,Path(tmp)/"test.zip",date(2026,12,13),True)

if __name__=="__main__":unittest.main()

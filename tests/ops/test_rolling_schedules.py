import datetime as dt
import importlib.util
import pathlib
import unittest

path = pathlib.Path(__file__).resolve().parents[2] / 'ops/scripts/maintain-demo-schedules.py'
spec = importlib.util.spec_from_file_location('rolling', path)
rolling = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rolling)

class RollingScheduleTests(unittest.TestCase):
    def test_every_doctor_has_five_workdays_and_two_rest_days(self):
        rows = rolling.roster(dt.date(2026,11,30), list('abcde'), ['center','south'])
        for doctor in 'abcde':
            self.assertEqual(5, len({x['schedule_date'] for x in rows if x['dentist_id']==doctor}))

    def test_both_clinics_have_real_planned_shifts_each_day(self):
        for today in [dt.date(2026,11,28), dt.date(2026,12,30)]:
            rows = rolling.roster(today, list('abcde'), ['center','south'])
            for offset in range(7):
                day = (today+dt.timedelta(days=offset)).isoformat()
                self.assertEqual({'center','south'}, {x['clinic_id'] for x in rows if x['schedule_date']==day})

    def test_doctor_never_overlaps_between_clinics_and_has_lunch_break(self):
        rows = rolling.roster(dt.date(2026,11,28), list('abcde'), ['center','south'])
        for doctor in 'abcde':
            for day in {x['schedule_date'] for x in rows}:
                shifts = [x for x in rows if x['dentist_id']==doctor and x['schedule_date']==day]
                self.assertLessEqual(len({x['clinic_id'] for x in shifts}),1)
                if shifts:
                    self.assertEqual([('09:00:00','12:00:00'),('14:00:00','17:00:00')],[(x['start_time'],x['end_time']) for x in shifts])

    def test_next_window_extends_across_year_without_duplicate_shifts(self):
        rows = rolling.roster(dt.date(2026,12,29), list('abcde'), ['center','south'])
        self.assertEqual('2027-01-04',max(x['schedule_date'] for x in rows))
        self.assertEqual(len(rows),len({rolling.signature(x) for x in rows}))

if __name__=='__main__': unittest.main()

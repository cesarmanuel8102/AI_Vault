from AlgorithmImports import *
from datetime import datetime, timedelta
import json


class MiembrosFondos(QCAlgorithm):
    def initialize(self):
        self.first = self.get_parameter("first")
        self.last = self.get_parameter("last")
        start = datetime.strptime(self.first, "%Y%m%d")
        end = datetime.strptime(self.last, "%Y%m%d")
        self.set_start_date(start.year, start.month, start.day)
        self.set_end_date(end.year, end.month, end.day)
        self.set_time_zone("America/New_York")
        self.spy = self.add_equity("SPY", Resolution.DAILY).symbol
        self.expected = int(self.get_parameter("days"))
        self.months = {}
        changes=json.loads(self.object_store.read(self.get_parameter("roster")))
        active=set()
        self.listing={}
        for month,(adds,drops) in sorted(changes.items()):
            active.difference_update(drops);active.update(adds)
            self.listing[month]=active.copy()
        self.ids = {}
        self.byday = {}
        self.universe_settings.resolution = Resolution.DAILY
        self.add_universe(self.select)

    def select(self, rows):
        date = self.time
        hours = self.securities[self.spy].exchange.hours
        if not hours.is_date_open(date):
            return []
        day = date.strftime("%Y%m%d")
        if not self.first <= day <= self.last:
            return []
        month = day[:6]
        if month not in self.months:
            self.months[month] = set(self.listing[month]) | set("SPY QQQ IWM DIA GLD USO".split())
        members = set()
        for row in rows:
            s = row.symbol
            if s.value in self.months[month]:
                i = self.ids.setdefault(str(s.id), len(self.ids))
                members.add((i, s.value))
        assert len(members) > 1500
        self.byday[day] = members
        return []

    def on_end_of_algorithm(self):
        assert len(self.byday) == self.expected
        last = set()
        changes = {}
        for day, members in sorted(self.byday.items()):
            changes[day] = [sorted(members-last), sorted(last-members)]
            last = members
        encoded = json.dumps(dict(sids=self.ids,changes=changes), separators=(",",":"))
        key = f"{self.project_id}/miembros-{self.first}-{self.last}.json"
        assert self.object_store.save(key,encoded) and self.object_store.read(key)==encoded
        self.set_runtime_statistic("Days",str(len(changes)))
        self.set_runtime_statistic("Distinct",str(len(self.ids)))

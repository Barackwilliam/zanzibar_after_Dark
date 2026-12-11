from types import SimpleNamespace

from django.test import SimpleTestCase

from apps.guest.routes import day_list, route_for


def trip(route, itinerary=""):
    return SimpleNamespace(route=route, itinerary=itinerary)


class RouteTests(SimpleTestCase):
    def test_days_places_distance_and_maps_links(self):
        r = route_for(trip("Arusha > Tarangire > Karatu\nSerengeti\nserengeti > ngorongoro crater > ARUSHA",
                           "Day 1 | Arusha to Tarangire. Elephants. Overnight in Karatu.\nDay 2 | Serengeti full day."))
        self.assertEqual([d["places"] for d in r["days"]],
                         ["Arusha → Tarangire → Karatu", "Serengeti", "Serengeti → Crater → Arusha"])
        self.assertEqual(r["days"][0]["title"], "Arusha to Tarangire")
        self.assertEqual(r["days"][0]["night"], "Karatu")
        self.assertEqual(r["days"][1]["km"], 0)  # siku nzima ndani ya eneo moja = kitanzi
        self.assertGreater(r["days"][0]["km"], 100)
        self.assertEqual(r["parks"], ["Tarangire", "Serengeti", "Ngorongoro"])
        self.assertEqual(r["nights"], 2)
        self.assertIn("waypoints=Tarangire", r["days"][0]["maps_url"])
        self.assertIn("maps/search/", r["days"][1]["maps_url"])
        self.assertEqual(len(r["stops"]), 5)

    def test_missing_or_unknown_route_hides_the_map(self):
        self.assertIsNone(route_for(trip("")))
        self.assertIsNone(route_for(trip("Paris > Rome")))
        self.assertIsNone(route_for(trip("Serengeti")))  # eneo moja tu si njia

    def test_day_list_splits_title_text_and_night(self):
        days = day_list(trip("", "Day 1 | Ngorongoro Crater. Big 5. Picnic lunch. Overnight at Karatu.\nno label line"))
        self.assertEqual(days[0], {"label": "Day 1", "title": "Ngorongoro Crater", "text": "Big 5. Picnic lunch.", "night": "Karatu"})
        self.assertEqual(days[1]["label"], "Day 2")

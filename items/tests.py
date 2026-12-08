from datetime import date
from django.contrib.auth.models import User
from django.test import TestCase
from .models import Item
from .matching import match_items


class MatchingEngineTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='matcher', password='test-password-123')

    def make_item(self, **overrides):
        data = {
            'item_type': 'lost', 'title': 'Navy blue Nike backpack',
            'description': 'Navy backpack with two front pockets found near library',
            'category': 'Bag', 'location': 'Library', 'date_event': date(2026, 12, 1),
            'reported_by': self.user, 'appearance': 'Rectangular fabric backpack with front pockets',
            'color': 'navy blue', 'brand': 'Nike', 'distinctive_features': 'red keychain on zip',
        }
        data.update(overrides)
        return Item.objects.create(**data)

    def test_related_opposite_report_ranks_above_unrelated_report(self):
        lost = self.make_item()
        related = self.make_item(item_type='found', title='Blue Nike bag found',
                                 description='Dark blue school backpack with red keychain near library',
                                 color='dark blue', date_event=date(2026, 12, 2))
        unrelated = self.make_item(item_type='found', title='Steel water bottle',
                                   description='Silver metal flask', category='Bottle',
                                   location='Sports ground', color='silver', brand='',
                                   appearance='Tall cylindrical metal bottle', distinctive_features='dent')
        matches = match_items(lost, [related, unrelated])
        self.assertTrue(matches)
        self.assertEqual(matches[0]['item'].pk, related.pk)

    def test_same_type_and_resolved_reports_are_ignored(self):
        lost = self.make_item()
        same_type = self.make_item(title='Another backpack')
        resolved = self.make_item(item_type='found', status='resolved')
        self.assertEqual(match_items(lost, [same_type, resolved]), [])

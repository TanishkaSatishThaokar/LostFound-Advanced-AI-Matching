
from django.contrib.auth.models import User
from django.db import models
from django.utils import timezone


class Profile(models.Model):
    """Extra signup information for each student."""
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    usn = models.CharField('USN', max_length=20)

    def __str__(self):
        return f'{self.user.first_name or self.user.username} ({self.usn})'


class Item(models.Model):
    TYPE_CHOICES = [('lost', 'Lost'), ('found', 'Found')]
    CATEGORY_CHOICES = [(c, c) for c in ('Bag', 'Electronics', 'ID card', 'Bottle', 'Other')]
    LOCATION_CHOICES = [(l, l) for l in ('Canteen', 'Library', 'Block A', 'Sports ground')]
    STATUS_CHOICES = [('open', 'Open'), ('resolved', 'Resolved')]

    EMOJI = {
        'Bag': '🎒',
        'Electronics': '🎧',
        'ID card': '🪪',
        'Bottle': '🍶',
        'Other': '📦'
    }

    item_type = models.CharField(max_length=5, choices=TYPE_CHOICES)
    title = models.CharField(max_length=120)
    description = models.TextField()
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES)
    location = models.CharField(max_length=30, choices=LOCATION_CHOICES)
    date_event = models.DateField('Date')
    image = models.ImageField(upload_to='items/', blank=True)
    # Extra structured attributes improve AI matching while remaining optional for older reports.
    appearance = models.TextField(blank=True, help_text='Shape, size, material, pattern, marks and other visible details.')
    color = models.CharField(max_length=60, blank=True)
    brand = models.CharField(max_length=80, blank=True)
    distinctive_features = models.TextField(blank=True, help_text='Stickers, scratches, keychains, initials or other unique details.')
    verification_detail = models.CharField(max_length=255, blank=True)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='open')
    reported_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='items')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'[{self.item_type}] {self.title}'

    @property
    def emoji(self):
        return self.EMOJI.get(self.category, '📦')

    @property
    def reported_ago(self):
        seconds = int((timezone.now() - self.created_at).total_seconds())
        if seconds < 3600:
            return f'{max(1, seconds // 60)} min ago'
        if seconds < 86400:
            h = seconds // 3600
            return f'{h} hr{"s" if h != 1 else ""} ago'
        d = seconds // 86400
        if d <= 30:
            return f'{d} day{"s" if d != 1 else ""} ago'
        return self.created_at.strftime('%b %d, %Y').replace(' 0', ' ')

    @property
    def match_label(self):
        return 'Returned to owner' if self.status == 'resolved' else 'Matching in progress'

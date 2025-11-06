from django.db import models

class Product(models.Model):
    CATEGORY_CHOICES = [
        ('Citrus', 'Citrus'),
        ('Berries', 'Berries'),
        ('Tropical', 'Tropical'),
        ('Stone Fruit', 'Stone Fruit'),
        ('Others', 'Others'),
    ]

    name = models.CharField(max_length=100)
    category = models.CharField(max_length=50, choices=CATEGORY_CHOICES, default='Others')
    price = models.DecimalField(max_digits=6, decimal_places=2)
    description = models.TextField(blank=True)
    image = models.ImageField(upload_to='products/', blank=True, null=True)  # ✅ only this one

    def __str__(self):
        return self.name

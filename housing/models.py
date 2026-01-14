from django.db import models

class House(models.Model):
    title = models.CharField(max_length=255, verbose_name="Title")
    city = models.CharField(max_length=50, verbose_name="City")
    region = models.CharField(max_length=50, verbose_name="District")  # e.g., LiCang
    neighborhood = models.CharField(max_length=50, verbose_name="Neighborhood", blank=True, null=True)
    community = models.CharField(max_length=100, verbose_name="Community Name")
    
    total_price = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="Total Price (Wan)")
    unit_price = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="Unit Price (Yuan/sqm)")
    
    layout = models.CharField(max_length=50, verbose_name="Layout") # e.g., 2室1厅
    size = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="Size (sqm)")
    
    direction = models.CharField(max_length=50, verbose_name="Facing", blank=True, null=True)
    floor = models.CharField(max_length=50, verbose_name="Floor", blank=True, null=True)
    year_built = models.CharField(max_length=20, verbose_name="Year Built", blank=True, null=True)
    
    url = models.URLField(verbose_name="Source URL", blank=True, null=True)
    created_at = models.DateTimeField(default=models.functions.Now)

    def __str__(self):
        return f"{self.city} - {self.community} - {self.layout}"

    class Meta:
        verbose_name = "House Source"
        verbose_name_plural = "House Sources"

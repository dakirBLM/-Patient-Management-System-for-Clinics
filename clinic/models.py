from django.db import models
from django.utils import timezone
class AnalysisCategory(models.Model):
    name = models.CharField(max_length=100)
    order = models.PositiveIntegerField(default=0)
    
    class Meta:
        ordering = ['order']
    
    def __str__(self):
        return self.name
class Analysis(models.Model):
    name = models.CharField(max_length=100)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    
    def __str__(self):
        return f"{self.name} (dzd{self.price})"

class Client(models.Model):
    PAYMENT_STATUS_CHOICES = [
        ('FULL', 'Fully Paid'),
        ('PART', 'Partially Paid'),
        ('NONE', 'Not Paid'),
    ]
    
    first_name = models.CharField(max_length=50)
    last_name = models.CharField(max_length=50)
    phone = models.CharField(max_length=20)
    age = models.PositiveIntegerField()
    unique_code = models.CharField(max_length=20, unique=True, editable=False)
    analyses = models.ManyToManyField(Analysis)
    total_price = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    amount_paid = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    amount_remaining = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    payment_status = models.CharField(max_length=4, choices=PAYMENT_STATUS_CHOICES, default='NONE')
    description = models.TextField(blank=True, null=True)
    notes = models.TextField(blank=True, null=True)
    date = models.DateTimeField(default=timezone.now)
    
    def save(self, *args, **kwargs):
        if not self.unique_code:
            # Generate a simple sequential ID (you can replace with UUID if preferred)
            last_client = Client.objects.order_by('-id').first()
            last_id = last_client.id if last_client else 0
            self.unique_code = f"CL-{last_id + 1:04d}"
            
        # Calculate remaining amount
        self.amount_remaining = self.total_price - self.amount_paid
        
        # Update payment status
        if self.amount_remaining <= 0:
            self.payment_status = 'FULL'
        elif self.amount_paid > 0:
            self.payment_status = 'PART'
        else:
            self.payment_status = 'NONE'
            
        super().save(*args, **kwargs)
    
    def __str__(self):
        return f"{self.first_name} {self.last_name} - {self.unique_code}"
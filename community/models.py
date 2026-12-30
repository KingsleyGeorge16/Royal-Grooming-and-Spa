from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator


class CommunityPost(models.Model):

    class PostType(models.TextChoices):
        REVIEW = 'REVIEW', 'Review'
        SUGGESTION = 'SUGGESTION', 'Suggestion'
        COMPLAINT = 'COMPLAINT', 'Complaint'

    class Status(models.TextChoices):
        PENDING = 'PENDING', 'Pending'
        APPROVED = 'APPROVED', 'Approved'
        REJECTED = 'REJECTED', 'Rejected'
        RESOLVED = 'RESOLVED', 'Resolved'

    post_type = models.CharField(
        max_length=20,
        choices=PostType.choices
    )

    name = models.CharField(
        max_length=150
    )

    email = models.EmailField()

    # Optional service associated with a review
    service = models.ForeignKey(
        'salon.Service',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='community_reviews'
    )

    # Customer rating: 1 to 5 stars
    rating = models.PositiveIntegerField(
        null=True,
        blank=True,
        validators=[
            MinValueValidator(1),
            MaxValueValidator(5)
        ]
    )

    message = models.TextField()

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING
    )

    # Owner can highlight selected approved reviews
    is_featured = models.BooleanField(
        default=False
    )

    admin_response = models.TextField(
        blank=True
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    updated_at = models.DateTimeField(
        auto_now=True
    )

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Community Post'
        verbose_name_plural = 'Community Posts'

    def __str__(self):
        return f'{self.name} - {self.get_post_type_display()}'

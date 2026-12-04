from django.db import models


class ThemeSettings(models.Model):
    """Apparence globale : couleurs, typographie, radius, mode sombre/clair.
    L'admin change tout ici, sans toucher au code."""
    site_name = models.CharField(max_length=120, default='Saint-Louis du Nord')
    logo = models.ImageField(upload_to='branding/', blank=True)
    favicon = models.ImageField(upload_to='branding/', blank=True)

    color_primary = models.CharField(max_length=9, default='#0B6E4F')
    color_secondary = models.CharField(max_length=9, default='#128C7E')
    color_accent = models.CharField(max_length=9, default='#F2B705')
    color_dark_mode = models.BooleanField(default=True, help_text='Mode sombre actif par defaut ?')
    allow_user_theme_switch = models.BooleanField(default=True)

    font_heading = models.CharField(max_length=80, default='Inter')
    font_body = models.CharField(max_length=80, default='Inter')
    border_radius = models.PositiveSmallIntegerField(default=12)
    animation_level = models.CharField(max_length=10, default='normal',
                                       choices=[('none', 'Aucune'), ('subtle', 'Subtile'),
                                                ('normal', 'Normale'), ('rich', 'Riche')])
    default_section_animation = models.CharField(max_length=20, default='fade',
        choices=[('fade', 'Fade'), ('slide', 'Slide'), ('zoom', 'Zoom'),
                 ('parallax', 'Parallax'), ('reveal', 'Reveal'), ('3d', '3D')])
    animation_duration_ms = models.PositiveIntegerField(default=800)
    animation_delay_ms = models.PositiveIntegerField(default=150)

    seo_default_title = models.CharField(max_length=180, blank=True)
    seo_default_description = models.TextField(blank=True)

    class Meta:
        verbose_name = 'Apparence du site'
        verbose_name_plural = 'Apparence du site'

    def save(self, *args, **kwargs):
        self.pk = 1  # singleton
        super().save(*args, **kwargs)

    @classmethod
    def load(cls):
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj


class MenuItem(models.Model):
    label = models.CharField(max_length=80)
    url = models.CharField(max_length=200)
    parent = models.ForeignKey('self', null=True, blank=True,
                               on_delete=models.CASCADE, related_name='children')
    order = models.PositiveSmallIntegerField(default=0)
    is_active = models.BooleanField(default=True)
    open_in_new_tab = models.BooleanField(default=False)

    class Meta:
        ordering = ('order',)


class Page(models.Model):
    slug = models.SlugField(unique=True)   # accueil, a-propos, epargne...
    title = models.CharField(max_length=180)
    is_active = models.BooleanField(default=True)
    requires_auth = models.BooleanField(default=False)
    seo_title = models.CharField(max_length=180, blank=True)
    seo_description = models.TextField(blank=True)
    seo_keywords = models.CharField(max_length=300, blank=True)
    og_image = models.ImageField(upload_to='seo/', blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.title


class Block(models.Model):
    """Page Builder : chaque section d'une page est un bloc deplacable."""
    BLOCK_TYPES = [
        ('hero', 'Hero'), ('text', 'Texte'), ('image', 'Image'), ('video', 'Video'),
        ('slider', 'Slider'), ('cards', 'Cartes'), ('stats', 'Statistiques'),
        ('testimonials', 'Temoignages'), ('faq', 'FAQ'), ('gallery', 'Galerie'),
        ('form', 'Formulaire'), ('map', 'Carte geographique'), ('pricing', 'Tarifs'),
        ('table', 'Tableau'), ('cta', "Appel a l'action"), ('newsletter', 'Newsletter'),
        ('partners', 'Partenaires'), ('products', 'Produits financiers'),
        ('news', 'Actualites'), ('calculator', 'Calculateur'), ('agencies', 'Agences'),
        ('contact', 'Contact'), ('custom_html', 'HTML personnalise'),
    ]
    page = models.ForeignKey(Page, on_delete=models.CASCADE, related_name='blocks')
    block_type = models.CharField(max_length=30, choices=BLOCK_TYPES)
    title = models.CharField(max_length=180, blank=True)
    subtitle = models.CharField(max_length=250, blank=True)
    content = models.JSONField(default=dict, blank=True,
        help_text='Contenu structure du bloc (boutons, items, images...)')
    background_image = models.ImageField(upload_to='blocks/', blank=True)
    background_video = models.FileField(upload_to='blocks/', blank=True)
    background_color = models.CharField(max_length=9, blank=True)
    text_color = models.CharField(max_length=9, blank=True)
    order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)
    animation_type = models.CharField(max_length=20, default='fade',
        choices=[('none', 'Aucune'), ('fade', 'Fade'), ('slide', 'Slide'),
                 ('zoom', 'Zoom'), ('parallax', 'Parallax'), ('reveal', 'Reveal'), ('3d', '3D')])
    animation_direction = models.CharField(max_length=10, default='left',
        choices=[('left', 'Gauche'), ('right', 'Droite'), ('up', 'Haut'), ('down', 'Bas')])
    animation_duration_ms = models.PositiveIntegerField(default=800)
    animation_delay_ms = models.PositiveIntegerField(default=150)

    class Meta:
        ordering = ('order',)

    def __str__(self):
        return f'{self.get_block_type_display()} - {self.page.slug} #{self.order}'


class Product(models.Model):
    name = models.CharField(max_length=120)
    slug = models.SlugField(unique=True)
    category = models.CharField(max_length=40, choices=[
        ('epargne', 'Epargne'), ('credit', 'Credit'), ('transfert', 'Transfert'),
        ('compte', 'Compte'), ('carte', 'Carte'), ('entreprise', 'Entreprises')])
    short_description = models.CharField(max_length=250)
    description = models.TextField(blank=True)
    image = models.ImageField(upload_to='products/', blank=True)
    interest_rate = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    min_amount = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)
    max_amount = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)
    features = models.JSONField(default=list, blank=True)
    order = models.PositiveSmallIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ('order',)


class News(models.Model):
    title = models.CharField(max_length=200)
    slug = models.SlugField(unique=True)
    category = models.CharField(max_length=60, default='Actualite')
    excerpt = models.CharField(max_length=300, blank=True)
    body = models.TextField()
    image = models.ImageField(upload_to='news/', blank=True)
    published_at = models.DateTimeField(auto_now_add=True)
    is_published = models.BooleanField(default=True)

    class Meta:
        verbose_name = 'Actualite'
        verbose_name_plural = 'Actualites'
        ordering = ('-published_at',)


class Agency(models.Model):
    name = models.CharField(max_length=120)
    address = models.CharField(max_length=250)
    city = models.CharField(max_length=80, default='Saint-Louis du Nord')
    phone = models.CharField(max_length=20, blank=True)
    email = models.EmailField(blank=True)
    latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    opening_hours = models.CharField(max_length=200, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name = 'Agence'


class Testimonial(models.Model):
    member_name = models.CharField(max_length=120)
    role = models.CharField(max_length=120, blank=True)
    photo = models.ImageField(upload_to='testimonials/', blank=True)
    quote = models.TextField()
    rating = models.PositiveSmallIntegerField(default=5)
    is_active = models.BooleanField(default=True)
    order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ('order',)


class FAQ(models.Model):
    question = models.CharField(max_length=250)
    answer = models.TextField()
    category = models.CharField(max_length=80, blank=True)
    order = models.PositiveSmallIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name = 'FAQ'
        verbose_name_plural = 'FAQ'
        ordering = ('order',)


class Partner(models.Model):
    name = models.CharField(max_length=120)
    logo = models.ImageField(upload_to='partners/')
    url = models.URLField(blank=True)
    order = models.PositiveSmallIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ('order',)


class ContactMessage(models.Model):
    name = models.CharField(max_length=120)
    email = models.EmailField()
    phone = models.CharField(max_length=20, blank=True)
    subject = models.CharField(max_length=200)
    message = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    is_handled = models.BooleanField(default=False)

    class Meta:
        ordering = ('-created_at',)


class SiteStat(models.Model):
    """Statistiques affichees sur le hero (reelles ou administrables)."""
    label = models.CharField(max_length=80)
    value = models.BigIntegerField()
    display_suffix = models.CharField(max_length=20, blank=True)  # 'HTG', '+', 'M'
    icon = models.CharField(max_length=40, blank=True)
    order = models.PositiveSmallIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ('order',)

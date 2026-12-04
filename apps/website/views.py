from django.shortcuts import render, get_object_or_404, redirect
from django.core.mail import send_mail
from django.conf import settings
from apps.cms.models import Page, News
from .forms import ContactForm


def page_view(request, slug='accueil'):
    page = get_object_or_404(Page, slug=slug, is_active=True)
    if page.requires_auth and not request.user.is_authenticated:
        return redirect('portal:login')
    blocks = page.blocks.filter(is_active=True)
    from apps.cms.models import Product, Agency, FAQ, Testimonial, SiteStat
    data = {
        'products': Product.objects.filter(is_active=True),
        'news': News.objects.filter(is_published=True)[:6],
        'agencies': Agency.objects.filter(is_active=True),
        'faqs': FAQ.objects.filter(is_active=True),
        'testimonials': Testimonial.objects.filter(is_active=True),
        'stats': SiteStat.objects.filter(is_active=True),
    }
    return render(request, 'website/page.html', {'page': page, 'blocks': blocks, **data})


def news_detail(request, slug):
    return render(request, 'website/news_detail.html',
                  {'item': get_object_or_404(News, slug=slug, is_published=True)})


def contact_submit(request):
    if request.method == 'POST':
        form = ContactForm(request.POST)
        if form.is_valid():
            msg = form.save()
            send_mail(f'Nouveau message: {msg.subject}', msg.message,
                      settings.DEFAULT_FROM_EMAIL, [settings.DEFAULT_FROM_EMAIL],
                      fail_silently=True)
            return redirect('/contact/?ok=1')
    return redirect('/contact/')

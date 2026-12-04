from .models import ThemeSettings, MenuItem

def site_settings(request):
    try:
        theme = ThemeSettings.load()
    except Exception:
        theme = None
    return {
        'theme': theme,
        'nav_items': MenuItem.objects.filter(parent=None, is_active=True),
    }

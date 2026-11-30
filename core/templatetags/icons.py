"""
{% icon "name" %} inlines a Lucide icon from templates/icons/<name>.svg.

Icons are from Lucide (https://lucide.dev, ISC license). Inline SVG uses the text color
(stroke="currentColor") and works offline, unlike loading an icon font from a CDN.
To add an icon, download it from https://lucide.dev/icons into templates/icons/.

    {% load icons %}
    {% icon "arrow-left" %}
    {% icon "users" "icon-sm" %}   <- optional extra CSS class
"""
import re
from functools import lru_cache

from django import template
from django.template.loader import get_template
from django.utils.safestring import mark_safe

register = template.Library()


@lru_cache(maxsize=None)
def _load(name):
    # The file's own <!-- license --> comment is dropped so it isn't repeated in every page.
    source = get_template(f'icons/{name}.svg').template.source
    svg = re.sub(r'<!--.*?-->', '', source, flags=re.S).strip()
    return re.sub(r'\s*\n\s*', ' ', svg)


@register.simple_tag
def icon(name, extra_class=''):
    svg = _load(name)
    classes = f'icon {extra_class}'.strip()
    # Icons sit next to visible text, so screen readers skip them (aria-hidden).
    svg = re.sub(r'class="[^"]*"', f'class="{classes}" aria-hidden="true" focusable="false"', svg, count=1)
    return mark_safe(svg)

import re

from markupsafe import Markup, escape


def highlight(title, query):
    """Returns the title as safe HTML, with each searched word inside <mark>."""
    words = sorted(set(query.split()), key=len, reverse=True)
    if not words:
        return escape(title)
    pattern = re.compile("(" + "|".join(re.escape(word) for word in words) + ")", re.IGNORECASE)
    # With one group, split() puts the matches at the odd positions.
    parts = pattern.split(title)
    return Markup("").join(
        Markup("<mark>{}</mark>").format(part) if index % 2 else escape(part)
        for index, part in enumerate(parts)
    )
